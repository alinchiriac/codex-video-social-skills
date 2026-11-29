#!/usr/bin/env python3
"""Local review/approval/duplicate protection. Metricool calls belong to the connected MCP tool."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from zoneinfo import ZoneInfo


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def write(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=path.parent,delete=False) as f:
        temp=Path(f.name);json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
    try:
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''):h.update(part)
    return h.hexdigest()


def resolve(base, value):
    p=Path(value).expanduser()
    return (base/p).resolve() if not p.is_absolute() else p.resolve()


def date(value, zone):
    dt=datetime.fromisoformat(value.replace('Z','+00:00'))
    if dt.tzinfo is None:raise ValueError('Use an ISO date with UTC offset to avoid ambiguous local times')
    return dt.astimezone(zone)


def validate(path):
    path=Path(path).resolve();manifest=read(path);base=path.parent
    if manifest.get('version')!=1:raise ValueError('Campaign version must be 1')
    brand=manifest.get('brand',{})
    if not str(brand.get('id','')).isdigit() or not brand.get('name'):
        raise ValueError('Resolve the real Metricool brand ID and name before preparing approval')
    zone=ZoneInfo(manifest.get('timezone','Europe/Bucharest'))
    posts=manifest.get('posts',[])
    if not posts:raise ValueError('Campaign needs posts')
    seen=set();assets={};stories={};normalized=[]
    for post in posts:
        ident=post['id']
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}',ident) or ident in seen:
            raise ValueError('Post IDs must be unique lowercase slugs')
        seen.add(ident)
        network=post['network']
        if network not in ('instagram','facebook','linkedin','tiktok','youtube'):
            raise ValueError('Unsupported network in this workflow')
        kind=post.get('kind','REEL')
        if kind not in ('REEL','POST','STORY'):raise ValueError('kind must be REEL, POST or STORY')
        if kind=='STORY' and network not in ('instagram','facebook'):raise ValueError('Stories require Instagram or Facebook')
        text=post.get('text','')
        if not isinstance(text,str):raise ValueError('Post text must be a string')
        if kind=='STORY' and text.strip():raise ValueError('Stories use no caption text in this workflow')
        if kind!='STORY' and not text.strip():raise ValueError('Finish the network-specific description before approval')
        if network=='instagram' and len(re.findall(r'(?<!\w)#[\w]+',text))>5:
            raise ValueError('Instagram descriptions allow at most five hashtags in this workflow')
        media=resolve(base,post['media_file'])
        if not media.is_file():raise ValueError(f'Missing final media: {media.name}')
        digest=sha(media)
        review_path=resolve(base,post['qa_review'])
        qa=read(review_path)
        if qa.get('media_sha256')!=digest:raise ValueError('QA review is not bound to the current final media bytes')
        if qa.get('technical')!='passed' or qa.get('visual')!='passed':
            raise ValueError('Final-file technical and visual QA must be passed before approval')
        for key in ('transcript','audio_listening','av_sync'):
            value=qa.get(key,'not_verified')
            if value not in ('passed','not_applicable','not_verified'):raise ValueError(f'Unresolved QA failure: {key}')
            if value=='not_verified' and key not in post.get('limitations',[]):
                raise ValueError(f'Disclose unverified {key} in limitations before approval')
        policy=post.get('media_policy','metricool_attachment')
        if policy not in ('metricool_attachment','public_link'):raise ValueError('Choose attachment or explicitly disclosed public_link media hosting')
        scheduled=post['scheduled_at']
        # "now" is an explicit relative instruction, materialized only after approval.
        dt=None if scheduled=='now' else date(scheduled,zone)
        if kind=='STORY':
            stories.setdefault(network,[]).append((post['id'],dt,scheduled))
        assets[ident]={'media_sha256':digest,'qa_sha256':sha(review_path)}
        normalized.append(dict(post,media_file=str(media),qa_review=str(review_path),
                               scheduled_at=dt.isoformat() if dt else 'now',media_policy=policy))
    for network,items in stories.items():
        if len(items)>1 and any(dt is None for _,dt,_ in items):
            raise ValueError('For multiple Stories choose explicit times at least one minute apart')
        times=sorted(dt.astimezone(timezone.utc) for _,dt,_ in items if dt is not None)
        if any((b-a).total_seconds()<60 for a,b in zip(times,times[1:])):
            raise ValueError('Stories on the same network must be at least one minute apart')
    material={'manifest':manifest,'assets':assets}
    fingerprint=hashlib.sha256(json.dumps(material,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return {'manifest':manifest,'fingerprint':fingerprint,'assets':assets,'posts':normalized}


def approve(path, approval_path, message, reference, accept_limits=False, now=None):
    data=validate(path);now=now or datetime.now(timezone.utc)
    if Path(approval_path).exists():raise ValueError('Approval receipt exists; use a new receipt after any new approval')
    if not message.strip() or not reference.strip():raise ValueError('Record the actual explicit user approval message and its chat reference')
    if any(p.get('limitations') for p in data['posts']) and not accept_limits:
        raise ValueError('Approval includes disclosed QA gaps; user must explicitly accept those before --accept-limits')
    for post in data['posts']:
        if post['scheduled_at']!='now' and date(post['scheduled_at'],timezone.utc)<=now:
            raise ValueError('Schedule has passed; prepare and approve a new time')
    receipt={'fingerprint':data['fingerprint'],'approved_at':now.isoformat(),
             'expires_at':(now+timedelta(minutes=15 if any(p['scheduled_at']=='now' for p in data['posts']) else 1440)).isoformat(),
             'user_message':message,'message_reference':reference,'accepted_disclosed_limits':accept_limits}
    write(approval_path,receipt);return receipt


@contextmanager
def locked(path):
    lock=Path(str(path)+'.lock');lock.parent.mkdir(parents=True,exist_ok=True)
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:raise ValueError('Ledger is locked; check the other operation before retrying')
    try:
        os.write(fd,str(os.getpid()).encode());os.close(fd);yield
    finally:lock.unlink(missing_ok=True)


def claim(path, approval_path, ledger_path, post_id, now=None):
    data=validate(path);approval=read(approval_path);now=now or datetime.now(timezone.utc)
    if approval.get('fingerprint')!=data['fingerprint']:raise ValueError('Approval invalidated by changed media, copy, schedule, QA or destinations')
    if date(approval['expires_at'],timezone.utc)<=now:raise ValueError('Approval expired; obtain a fresh explicit approval')
    post=next((p for p in data['posts'] if p['id']==post_id),None)
    if not post:raise ValueError('Unknown post ID')
    dt=now+timedelta(minutes=3) if post['scheduled_at']=='now' else date(post['scheduled_at'],timezone.utc)
    if dt<=now:raise ValueError('Scheduled time passed; never silently change an approved time')
    with locked(ledger_path):
        ledger=read(ledger_path) if Path(ledger_path).exists() else {'fingerprint':data['fingerprint'],'posts':{}}
        if ledger['fingerprint']!=data['fingerprint']:raise ValueError('Ledger belongs to another version; reconcile remote posts before continuing')
        if post_id in ledger['posts']:raise ValueError('Post already claimed/submitted; reconcile its remote status instead of creating a duplicate')
        intent={'post_id':post_id,'brand':data['manifest']['brand'],'network':post['network'],'kind':post.get('kind','REEL'),
                'text':post['text'],'media_file':post['media_file'],'media_sha256':data['assets'][post_id]['media_sha256'],
                'media_policy':post['media_policy'],'scheduled_at':dt.astimezone(ZoneInfo(data['manifest'].get('timezone','Europe/Bucharest'))).isoformat(),
                'timezone':data['manifest'].get('timezone','Europe/Bucharest'),'auto_publish':True,
                'limitations':post.get('limitations',[])}
        ledger['posts'][post_id]={'state':'submitting','claimed_at':now.isoformat(),'intent':intent}
        write(ledger_path,ledger)
    return intent


def record(ledger_path, post_id, state, evidence_path, remote_id=None, planner_url=None):
    if state not in ('scheduled','published','failed','unknown'):raise ValueError('Invalid remote result state')
    evidence=Path(evidence_path)
    if not evidence.is_file() or not evidence.stat().st_size:raise ValueError('Save actual Metricool response/readback evidence first')
    if state in ('scheduled','published') and not remote_id:raise ValueError('A confirmed remote post ID is required')
    if planner_url and not planner_url.startswith('https://'):raise ValueError('Planner URL must use HTTPS')
    with locked(ledger_path):
        ledger=read(ledger_path)
        item=ledger['posts'].get(post_id)
        if not item:raise ValueError('Post must be claimed before recording a result')
        if item['state']=='published':raise ValueError('Published receipt is final; append a correction separately')
        item.update(state=state,remote_id=remote_id,planner_url=planner_url,
                    evidence_file=str(evidence.resolve()),evidence_sha256=sha(evidence),
                    recorded_at=datetime.now(timezone.utc).isoformat())
        write(ledger_path,ledger)
    return item


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('review');s.add_argument('manifest')
    s=sub.add_parser('approve');s.add_argument('manifest');s.add_argument('--out',required=True)
    s.add_argument('--message',required=True);s.add_argument('--reference',required=True);s.add_argument('--accept-limits',action='store_true')
    s=sub.add_parser('claim');s.add_argument('manifest');s.add_argument('post_id');s.add_argument('--approval',required=True);s.add_argument('--ledger',required=True)
    s=sub.add_parser('record');s.add_argument('ledger');s.add_argument('post_id');s.add_argument('--state',choices=['scheduled','published','failed','unknown'],required=True)
    s.add_argument('--evidence',required=True);s.add_argument('--remote-id');s.add_argument('--planner-url')
    a=p.parse_args()
    if a.command=='review':result=validate(a.manifest)
    elif a.command=='approve':result=approve(a.manifest,a.out,a.message,a.reference,a.accept_limits)
    elif a.command=='claim':result=claim(a.manifest,a.approval,a.ledger,a.post_id)
    else:result=record(a.ledger,a.post_id,a.state,a.evidence,a.remote_id,a.planner_url)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError) as e:
        print(f'Error: {e}',file=sys.stderr);sys.exit(2)
