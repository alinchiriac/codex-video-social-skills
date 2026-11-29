#!/usr/bin/env python3
"""Prepare distinct vertical reel edits from editorial selections and local timed words."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from video import plan, save, file_identity


def prepare(source, words, selections, out, profile=None):
    source=Path(source).resolve();out=Path(out).resolve();profile=profile or {}
    if words.get('timeline')!='source':raise ValueError('Words must be source-time transcription')
    if words.get('input_media') and words['input_media']!=file_identity(source):
        raise ValueError('Word transcript belongs to different or changed footage')
    if len(selections)!=3:raise ValueError('This batch requires exactly three editorial selections')
    if (out/'bundle.json').exists():raise ValueError('Bundle exists; use a new working directory')
    size=profile.get('size',[1080,1920])
    if size[1]<=size[0]:raise ValueError('Reels require a portrait output size')
    all_words=[w for s in words['segments'] for w in s.get('words',[])]
    seen=set();ranges=set();pending=[];bundle={'version':1,'source':file_identity(source),'reels':[]}
    for n,select in enumerate(selections,1):
        ident=select['id']
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}',ident) or ident in seen:
            raise ValueError('Reel IDs must be unique lowercase slugs')
        if not select.get('title') or not select.get('reason'):raise ValueError('Each reel needs a title and editorial reason')
        seen.add(ident)
        clips=[dict(c,source=str(source),id=c.get('id',f'{ident}-{i+1}')) for i,c in enumerate(select['clips'])]
        signature=tuple((c['in'],c['out']) for c in clips)
        if signature in ranges:raise ValueError('Three reels must not be identical copies of one selection')
        ranges.add(signature)
        edit={'version':1,'size':size,'fps':profile.get('fps',30),'clips':clips,
              'caption_style':dict(mode='active_word',highlight_color=profile.get('highlight_color','#FFD54A'),
                                  base_color=profile.get('base_color','#FFFFFF'))}
        if profile.get('caption_font'):edit['caption_font']=profile['caption_font']
        tl=plan(edit,out);cues=[]
        # A picture-only reframing cut must not split/drop a word in continuous audio.
        runs=[]
        for clip in tl['clips']:
            if runs and runs[-1]['source']==clip['source'] and abs(runs[-1]['source_out']-clip['source_in'])<1e-7:
                runs[-1]['source_out']=clip['source_out'];runs[-1]['end']=clip['end']
            else:runs.append(dict(clip))
        for clip in runs:
            kept=[]
            for word in all_words:
                a,b=word['start'],word['end']
                if b<=clip['source_in'] or a>=clip['source_out']:continue
                if a<clip['source_in']-.02 or b>clip['source_out']+.02:
                    raise ValueError(f"Word overlaps a cut in {ident}: {word['text']}. Inspect the source boundary and correct verified timings.")
                kept.append({'text':word['text'].strip(),
                             'start':round(clip['start']+max(a,clip['source_in'])-clip['source_in'],6),
                             'end':round(clip['start']+min(b,clip['source_out'])-clip['source_in'],6)})
            if not kept:raise ValueError(f'No retained timed words for {ident}; inspect selection/transcript')
            group=[]
            def flush():
                if group:
                    cues.append({'start':group[0]['start'],'end':min(clip['end'],group[-1]['end']+.08),
                                 'text':' '.join(w['text'] for w in group),'words':list(group)})
                    group.clear()
            for word in kept:
                if group and (len(' '.join(w['text'] for w in group)+' '+word['text'])>30 or
                              len(group)>=4 or word['end']-group[0]['start']>2.2 or word['start']-group[-1]['end']>.7):flush()
                group.append(word)
                if word['text'].endswith(('.', '?', '!')):flush()
            flush()
        # Keep the same output-time map for picture and every word highlight.
        for a,b in zip(cues,cues[1:]):a['end']=min(a['end'],b['start'])
        edit['captions']=cues
        plan(edit,out)
        folder=out/f'{n:02}-{ident}'
        if folder.exists():raise ValueError('A reel directory already exists; choose a fresh bundle directory')
        pending.append((folder,edit,select))
        bundle['reels'].append({'id':ident,'title':select['title'],'reason':select['reason'],
                               'edit':str(folder/'edit.json'),'duration':tl['duration']})
    for folder,edit,select in pending:
        save(folder/'edit.json',edit)
        (folder/'selection.md').write_text(f"# {select['title']}\n\n{select['reason']}\n",encoding='utf8')
    save(out/'bundle.json',bundle)
    return bundle


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('prepare');s.add_argument('source');s.add_argument('--words',required=True)
    s.add_argument('--selects',required=True);s.add_argument('--out',required=True);s.add_argument('--profile')
    s=sub.add_parser('render');s.add_argument('bundle');s.add_argument('--version',default='v1')
    args=p.parse_args()
    if args.command=='prepare':
        profile=json.loads(Path(args.profile).read_text()) if args.profile else {}
        result=prepare(args.source,json.loads(Path(args.words).read_text()),
                       json.loads(Path(args.selects).read_text()),args.out,profile)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    else:
        if not re.fullmatch(r'v[1-9][0-9]*',args.version):raise ValueError('Version must be v1, v2, ...')
        bundle=Path(args.bundle).resolve();data=json.loads(bundle.read_text())
        for reel in data['reels']:
            output=bundle.parent/'deliver'/f"{reel['id']}-{args.version}.mp4"
            subprocess.run([sys.executable,str(Path(__file__).with_name('video.py')),'render',reel['edit'],'--out',str(output)],check=True)


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as e:
        print(f'Error: {e}',file=sys.stderr);sys.exit(2)
