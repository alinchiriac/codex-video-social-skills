#!/usr/bin/env python3
"""Local, dependency-light editing helpers. No network calls except optional model download."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def run(args, cwd=None):
    p = subprocess.run([str(x) for x in args], cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f'{Path(str(args[0])).name} failed:\n{p.stderr[-6000:]}')
    return p.stdout, p.stderr


def exe(name):
    value = os.environ.get(name.upper() + '_PATH') or shutil.which(name)
    if not value:
        raise ValueError(f'Missing {name}: install it or set {name.upper()}_PATH')
    return value


def probe(path):
    out, _ = run([exe('ffprobe'), '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path])
    return json.loads(out)


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def number(value, name, low=0, high=float('inf')):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f'{name} must be a finite number in [{low}, {high}]')
    return value


def resolve(base, value):
    p = Path(value).expanduser()
    return (base / p).resolve() if not p.is_absolute() else p.resolve()


def plan(spec, base):
    """Validate intent and derive an occurrence-aware output timeline on a CFR grid."""
    if spec.get('version', 1) != 1:
        raise ValueError('Unsupported edit format version')
    fps = number(spec.get('fps', 30), 'fps', 1, 120)
    size = spec.get('size', [1080, 1920])
    if len(size) != 2 or any(type(v) is not int or v < 64 or v > 7680 or v % 2 for v in size):
        raise ValueError('size requires two even integers between 64 and 7680')
    if not spec.get('clips'):
        raise ValueError('clips must be nonempty')
    clips, seen, cache, total = [], set(), {}, 0
    for c in spec['clips']:
        ident = c['id']
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError('clip IDs must be unique nonempty strings')
        seen.add(ident)
        source = resolve(base, c['source'])
        if source not in cache:
            cache[source] = probe(source)
        meta = cache[source]
        videos = [s for s in meta['streams'] if s['codec_type'] == 'video']
        if not videos:
            raise ValueError(f'No video: {source}')
        v = videos[0]
        if v.get('color_transfer') in ('smpte2084', 'arib-std-b67') or v.get('color_primaries') == 'bt2020':
            raise ValueError('HDR/BT.2020 source needs an explicit color-managed renderer')
        duration = float(meta['format']['duration'])
        start = number(c['in'], 'in', 0, duration)
        end = number(c['out'], 'out', start, duration)
        first, last = math.ceil(start * fps - 1e-8), math.floor(end * fps + 1e-8)
        n = last - first
        if n < 1:
            raise ValueError(f'Clip {ident} is shorter than one frame')
        anchor = c.get('anchor', [0.5, 0.5])
        if len(anchor) != 2:
            raise ValueError('anchor needs x,y')
        for x in anchor:
            number(x, 'anchor', 0, 1)
        fit=c.get('fit','cover')
        if fit not in ('cover','contain'):
            raise ValueError('clip fit must be cover or contain')
        z = c.get('zoom', [1, 1])
        if len(z) != 2:
            raise ValueError('zoom needs start,end')
        for x in z:
            number(x, 'zoom', 1, 1.15)
        clips.append(dict(id=ident, source=str(source), source_in=first/fps, source_out=last/fps,
                          start=total/fps, end=(total+n)/fps, frames=n, anchor=anchor, zoom=z, fit=fit,
                          has_audio=any(s['codec_type'] == 'audio' for s in meta['streams'])))
        total += n
    duration = total / fps
    previous = 0
    for cue in spec.get('captions', []):
        a = number(cue['start'], 'caption start', previous, duration)
        b = number(cue['end'], 'caption end', a, duration)
        if b <= a or not isinstance(cue['text'], str) or not cue['text'].strip():
            raise ValueError('captions require text and positive duration')
        style=spec.get('caption_style',{})
        mode=style.get('mode','phrase')
        if mode not in ('phrase','active_word','emphasis'):
            raise ValueError('caption_style.mode must be phrase, active_word or emphasis')
        if mode=='active_word':
            words=cue.get('words',[])
            if not words or ' '.join(w['text'] for w in words).split()!=cue['text'].split():
                raise ValueError('Active captions require timed words matching the displayed cue text')
            last=a
            for word in words:
                wa=number(word['start'],'word start',last,b)
                wb=number(word['end'],'word end',wa,b)
                if wb<=wa: raise ValueError('Word duration must be positive')
                last=wb
        if mode=='emphasis':
            count=len(cue['text'].split())
            if not cue.get('emphasis') or any(type(i) is not int or not 0<=i<count for i in cue['emphasis']):
                raise ValueError('Emphasis captions require valid zero-based word indices')
        previous = b
    overlays = spec.get('overlays', [])
    if len(overlays) > 8:
        raise ValueError('More than 8 overlays: precompose a graphics track in another renderer')
    for o in overlays:
        a = number(o['start'], 'overlay start', 0, duration)
        if number(o['end'], 'overlay end', a, duration) <= a:
            raise ValueError('overlay duration must be positive')
        for key in ('x', 'y'):
            number(o.get(key, 0.5), key, 0, 1)
        path = resolve(base, o['file'])
        if not path.is_file():
            raise ValueError(f'Missing overlay: {path}')
    if spec.get('music'):
        number(spec['music'].get('gain_db', -24), 'music gain_db', -60, 0)
        if not resolve(base, spec['music']['file']).is_file():
            raise ValueError('Missing music file')
    return dict(version=1, fps=fps, size=size, frames=total, duration=duration, clips=clips,
                captions=spec.get('captions', []), caption_style=spec.get('caption_style',{}), overlays=overlays,
                expected_audio=any(c['has_audio'] for c in clips) or bool(spec.get('music')))


def stamp(t):
    ms = round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def caption_track(work, tl, font_path=None, style=None):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ValueError('Captions need libass in FFmpeg or optional Pillow')
    w, h = tl['size']
    style=style or {}
    mode=style.get('mode','phrase')
    base=style.get('base_color','#FFFFFF')
    accent=style.get('highlight_color','#FFD54A')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',base) or not re.fullmatch(r'#[0-9a-fA-F]{6}',accent):
        raise ValueError('Caption colors must be #RRGGBB')
    if mode!='phrase' and base.lower()==accent.lower():
        raise ValueError('Highlight must differ from base text color')
    ratio=number(style.get('font_ratio',.062 if h>w else .047),'font_ratio',.02,.12)
    bottom=number(style.get('bottom',.23 if h>w else .20),'caption bottom',.05,.45)
    stroke=max(2,round(w*.003))
    paths = [font_path] if font_path else [
        '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
        'C:/Windows/Fonts/arialbd.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans.ttf']
    font = None
    for candidate in paths:
        try:
            font = ImageFont.truetype(candidate, max(12, round(w*ratio)))
            break
        except OSError:
            pass
    if font is None:
        raise ValueError('No caption font found; set caption_font to a TTF/OTF file')
    blank = Image.new('RGBA',(w,h))
    blank.save(work/'blank.png')
    entries, cursor = [], 0
    for i,c in enumerate(tl['captions']):
        start, end = round(c['start']*tl['fps']), round(c['end']*tl['fps'])
        if start < cursor or end <= start:
            raise ValueError('Caption cues overlap or collapse on the output frame grid')
        if start > cursor:
            entries.append(('blank.png',start-cursor))
        text_words=c['text'].split()
        # A fixed layout for the whole phrase prevents movement when a word changes color.
        draw=ImageDraw.Draw(blank)
        lines=[]
        line=[]
        for index,word in enumerate(text_words):
            candidate=' '.join(text_words[k] for k in line+[index])
            if draw.textlength(candidate,font=font)>w*.84:
                if not line or draw.textlength(word,font=font)>w*.84:
                    raise ValueError('A caption word exceeds the safe width')
                lines.append(line);line=[]
            line.append(index)
        if line:lines.append(line)
        if len(lines)>2:
            raise ValueError('Caption exceeds two lines; split the cue rather than shrinking the font')
        ascent,descent=font.getmetrics()
        line_h=ascent+descent+round(w*.008)
        y0=round(h*(1-bottom)-line_h*len(lines))
        def paint(active):
            im=blank.copy();d=ImageDraw.Draw(im)
            for row,indices in enumerate(lines):
                phrase=' '.join(text_words[k] for k in indices)
                line_w=d.textlength(phrase,font=font)
                x=(w-line_w)/2
                for k in indices:
                    color=accent if (k==active if mode=='active_word' else k in c.get('emphasis',[])) else base
                    d.text((x,y0+row*line_h),text_words[k],font=font,fill=color,
                           stroke_width=stroke,stroke_fill='black')
                    x+=d.textlength(text_words[k]+' ',font=font)
            return im
        windows=[]
        if mode=='active_word':
            for k,word in enumerate(c['words']):
                a=max(start,round(word['start']*tl['fps']))
                b=min(end,round(word['end']*tl['fps']))
                if b>a:windows.append((a,b,k))
        bounds=sorted({start,end}|{v for a,b,k in windows for v in (a,b)})
        painted={}
        for a,b in zip(bounds,bounds[1:]):
            active=next((k for x,y,k in windows if x<=a<y),None)
            key=active if mode=='active_word' else 'fixed'
            if key not in painted:
                name=f'caption-{i:05}-{key}.png'
                paint(active).save(work/name)
                painted[key]=name
            entries.append((painted[key],b-a))
        cursor=end
    if cursor<tl['frames']:
        entries.append(('blank.png',tl['frames']-cursor))
    listing=''.join(f"file '{name}'\nduration {n/tl['fps']:.12f}\n" for name,n in entries)
    listing+=f"file '{entries[-1][0]}'\n"
    (work/'caption-list.txt').write_text(listing)
    run([exe('ffmpeg'),'-v','error','-nostdin','-n','-f','concat','-safe','1',
         '-i','caption-list.txt','-vf',f"fps={tl['fps']}",'-t',tl['duration'],
         '-c:v','ffv1','-pix_fmt','bgra','caption-track.mkv'],cwd=work)


def render(args):
    intent = Path(args.edit).resolve()
    spec = json.loads(intent.read_text(encoding='utf8'))
    tl = plan(spec, intent.parent)
    out = Path(args.out).resolve()
    if out.exists():
        raise ValueError('Output exists; choose a new version filename')
    out.parent.mkdir(parents=True, exist_ok=True)
    receipt = out.with_suffix('.timeline.json')
    if receipt.exists():
        raise ValueError('Timeline receipt exists; choose a new version filename')
    ff = exe('ffmpeg')
    w, h = tl['size']
    fps = tl['fps']
    # Segment intermediates are lossless video + PCM: only the final audio is AAC encoded.
    with tempfile.TemporaryDirectory(prefix='video-edit-', dir=out.parent) as td:
        work = Path(td)
        for i, c in enumerate(tl['clips']):
            d = c['frames']/fps
            x, y = c['anchor']
            z0, z1 = c['zoom']
            vf = (f'fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,'
                  f'crop={w}:{h}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1')
            if z0 != 1 or z1 != 1:
                vf += (f",zoompan=z='{z0}+({z1}-{z0})*on/{max(1,c['frames']-1)}':"
                       f"x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}':d=1:s={w}x{h}:fps={fps}")
            if c['fit']=='contain':
                if c['zoom']!=[1,1]:
                    raise ValueError('Contain layout requires zoom [1,1] to preserve the whole picture')
                vf=f'fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x10131A,setsar=1'
            cmd = [ff, '-v', 'error', '-nostdin', '-n', '-ss', c['source_in'], '-i', c['source']]
            if not c['has_audio']:
                cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
            ai = '0:a:0' if c['has_audio'] else '1:a:0'
            af = (f'atrim=duration={d},asetpts=PTS-STARTPTS,aresample=48000,'
                  f'aformat=channel_layouts=stereo,apad,atrim=duration={d},'
                  f'afade=t=in:d={min(.005,d/4)},afade=t=out:st={max(0,d-.005)}:d={min(.005,d/4)}')
            cmd += ['-vf', vf+',setpts=PTS-STARTPTS', '-af', af,
                    '-map', '0:v:0', '-map', ai, '-t', d, '-c:v', 'ffv1', '-level', '3',
                    '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', work/f'{i:05}.mkv']
            run(cmd)
        (work/'join.txt').write_text(''.join(f"file '{i:05}.mkv'\n" for i in range(len(tl['clips']))))
        cmd = [ff, '-v', 'error', '-nostdin', '-n', '-f', 'concat', '-safe', '1', '-i', 'join.txt']
        filters, label = [], '0:v:0'
        for i, o in enumerate(tl['overlays'], 1):
            cmd += ['-loop', '1', '-i', resolve(intent.parent, o['file'])]
            nxt = f'o{i}'
            filters.append(f"[{label}][{i}:v]overlay=x=(W-w)*{o.get('x',.5)}:y=(H-h)*{o.get('y',.5)}:enable='gte(t,{o['start']})*lt(t,{o['end']})'[{nxt}]")
            label = nxt
        extra_inputs = 0
        if tl['captions']:
            available, _ = run([ff, '-hide_banner', '-filters'])
            srt = '\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(tl['captions'],1))+'\n'
            (work/'captions.srt').write_text(srt, encoding='utf8')
            # libass scales style units to its default 384x288 script resolution.
            if ' subtitles ' in available and spec.get('caption_style',{}).get('mode','phrase')=='phrase' and not spec.get('caption_style'):
                filters.append(f"[{label}]subtitles=filename=captions.srt:force_style='FontSize=18,Outline=2,MarginV=40'[captioned]")
            else:
                fp = resolve(intent.parent, spec['caption_font']) if spec.get('caption_font') else None
                caption_track(work, tl, str(fp) if fp else None, spec.get('caption_style'))
                extra_inputs = 1
                cmd += ['-i', 'caption-track.mkv']
                filters.append(f"[{label}][{len(tl['overlays'])+1}:v]overlay=eof_action=pass[captioned]")
            label = 'captioned'
        audio = '0:a:0'
        if spec.get('music'):
            m = spec['music']
            idx = len(tl['overlays'])+1+extra_inputs
            cmd += ['-stream_loop', '-1', '-i', resolve(intent.parent, m['file'])]
            filters.append(f"[{idx}:a]atrim=duration={tl['duration']},asetpts=PTS-STARTPTS,volume={m.get('gain_db',-24)}dB,afade=t=in:d=0.3,afade=t=out:st={max(0,tl['duration']-.6)}:d=0.6[bed]")
            if m.get('duck', True):
                filters += ['[0:a:0]asplit=2[voice][key]', '[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=250[ducked]', '[voice][ducked]amix=inputs=2:duration=first:normalize=0[mixed]']
            else:
                filters.append('[0:a:0][bed]amix=inputs=2:duration=first:normalize=0[mixed]')
            audio = 'mixed'
        if filters:
            cmd += ['-filter_complex', ';'.join(filters)]
        cmd += ['-map', f'[{label}]' if label != '0:v:0' else label,
                '-map', '[mixed]' if audio == 'mixed' else audio,
                '-t', tl['duration'], '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
                '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
        run(cmd, cwd=work)
        if tl['captions']:
            shutil.copyfile(work/'captions.srt', out.with_suffix('.srt'))
    tl['render'] = str(out)
    tl['intent'] = str(intent)
    save(receipt, tl)
    print(json.dumps({'video':str(out), 'timeline':str(receipt)}, indent=2))


def frames(path, out, times):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    evidence = []
    for i, t in enumerate(sorted(set(max(0,t) for t in times))):
        dest = out / f'{i:04}-{t:.3f}.jpg'
        run([exe('ffmpeg'), '-v', 'error', '-nostdin', '-y', '-ss', t, '-i', path,
             '-frames:v', '1', '-vf', 'scale=640:-2', dest])
        if not dest.is_file():
            raise ValueError(f'No frame at {t}: {path}')
        evidence.append({'time':t, 'file':str(dest.resolve())})
    save(out/'index.json', evidence)
    return evidence


def filmstrip(path, out, fps=4, start=0, end=None):
    """Batch dense evidence extraction; timestamps label nominal sampling bins."""
    path, out = Path(path).resolve(), Path(out).resolve()
    duration = float(probe(path)['format']['duration'])
    fps = number(fps, 'sampling fps', .5, 8)
    start = number(start, 'start', 0, duration)
    end = duration if end is None else number(end, 'end', start, duration)
    if end <= start:
        raise ValueError('filmstrip end must follow start')
    if math.ceil((end-start)*fps) > 20000:
        raise ValueError('More than 20000 samples: choose a smaller time window or sampling rate')
    out.mkdir(parents=True, exist_ok=True)
    if list(out.glob('frame-*.jpg')) or (out/'index.json').exists():
        raise ValueError('Filmstrip evidence exists; choose a new evidence directory')
    run([exe('ffmpeg'),'-v','error','-nostdin','-n','-ss',start,'-i',path,'-t',end-start,
         '-vf',f'fps={fps},scale=512:-2','-q:v','3',out/'frame-%06d.jpg'])
    items=[dict(time=round(start+i/fps,6),file=str(f)) for i,f in enumerate(sorted(out.glob('frame-*.jpg')))]
    if not items:
        raise ValueError('No dense evidence frames were extracted')
    sheets=[]
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        pass
    else:
        with Image.open(items[0]['file']) as first:
            portrait=first.height>first.width
            tw=384 if portrait else 512
            th=round(first.height*tw/first.width)
        per_page=12 if portrait else 24
        for offset in range(0,len(items),per_page):
            batch=items[offset:offset+per_page]
            # Portrait evidence stays phone-width rather than shrinking into a landscape tile.
            sheet=Image.new('RGB',(tw*3,(th+24)*math.ceil(len(batch)/3)),(18,18,18))
            draw=ImageDraw.Draw(sheet)
            for j,item in enumerate(batch):
                with Image.open(item['file']) as im:
                    im.thumbnail((tw,th))
                    x,y=j%3*tw,j//3*(th+24)
                    sheet.paste(im,(x,y))
                draw.text((x+8,y+th+2),f"~{item['time']:.3f}s",fill='white')
            dest=out/f'sheet-{offset//per_page+1:04}.jpg'
            sheet.save(dest,quality=90)
            sheets.append(str(dest))
    result=dict(fps=fps,start=start,end=end,frames=items,sheets=sheets,
                time_precision='nominal sampling bins; allow one sampling period; use exact frame grabs at joins',
                reviewed=False)
    save(out/'index.json',result)
    return result


def audio_scan(path):
    """Measure digital full-scale runs. This is not a general distortion detector."""
    from array import array
    meta=probe(path)
    stream=next(s for s in meta['streams'] if s['codec_type']=='audio')
    channels=stream['channels']
    counts=[0]*channels
    runs=[0]*channels
    maxima=[0]*channels
    peak=0.0
    total=0
    invalid=0
    with tempfile.TemporaryFile() as log:
        proc=subprocess.Popen([exe('ffmpeg'),'-v','error','-nostdin','-i',str(path),
            '-map','0:a:0','-vn','-ar','48000','-acodec','pcm_f32le','-f','f32le','-'],
            stdout=subprocess.PIPE,stderr=log)
        try:
            while True:
                block=proc.stdout.read(65536)
                if not block: break
                values=array('f')
                values.frombytes(block)
                if sys.byteorder!='little': values.byteswap()
                for value in values:
                    ch=total%channels
                    total+=1
                    if not math.isfinite(value):
                        invalid+=1
                        continue
                    peak=max(peak,abs(value))
                    if abs(value)>=.999:
                        counts[ch]+=1
                        runs[ch]+=1
                        maxima[ch]=max(maxima[ch],runs[ch])
                    else:
                        runs[ch]=0
            code=proc.wait()
            if code:
                log.seek(0)
                raise RuntimeError('Audio decode failed: '+log.read().decode(errors='replace')[-2000:])
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.kill();proc.wait()
    if not total:
        raise ValueError('Empty decoded audio')
    return dict(channels=channels,samples=total,invalid_samples=invalid,sample_peak_linear=peak,
                near_full_scale_samples=counts,max_consecutive_full_scale_samples=maxima,
                clipping_candidate=any(n>=3 for n in maxima),
                limitation='Full-scale runs are candidates; clean numbers do not rule out distortion, clicks, masking or AV desynchronization')


def file_identity(path):
    path=Path(path).resolve()
    st=path.stat()
    return dict(path=str(path),size=st.st_size,mtime_ns=st.st_mtime_ns)


def qa(args):
    path = Path(args.source).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    meta = probe(path)
    duration = float(meta['format']['duration'])
    report = dict(video=str(path), probe=meta, errors=[], candidates={}, coverage={
        'decode':'not_run', 'duration':'not_checked', 'loudness':'not_run',
        'framing':'not_reviewed', 'caption_meaning_and_sync':'not_reviewed',
        'seam_listening':'not_reviewed', 'music_fit':'not_reviewed', 'story':'not_reviewed',
        'av_sync':'not_verified', 'distortion_listening':'not_reviewed',
        'render_transcript':'not_provided', 'independent_video_review':'not_run'})
    tl = json.loads(Path(args.timeline).read_text()) if args.timeline else None
    if tl:
        report['coverage']['duration'] = 'checked'
        if abs(duration-tl['duration']) > max(.10,2/tl['fps']):
            report['errors'].append('Duration differs from edit intent')
    audio = any(s['codec_type']=='audio' for s in meta['streams'])
    if tl and tl.get('expected_audio') and not audio:
        report['errors'].append('Missing expected audio')
    cmd = [exe('ffmpeg'), '-v', 'info', '-nostdin', '-i', path, '-vf',
           'blackdetect=d=0.15:pix_th=0.10,freezedetect=n=0.003:d=0.8']
    if audio:
        cmd += ['-af', 'silencedetect=noise=-38dB:d=0.4,ebur128=peak=true']
    cmd += ['-f', 'null', '-']
    try:
        _, logs = run(cmd)
        report['coverage']['decode'] = 'checked'
        report['coverage']['loudness'] = 'measured' if audio else 'no_audio'
        (out/'ffmpeg-analysis.log').write_text(logs)
        for name, token in [('black','black_start:'),('freeze','freeze_start:'),('silence','silence_start:')]:
            report['candidates'][name] = [line for line in logs.splitlines() if token in line]
        report['audio_summary'] = logs[logs.rfind('Summary:'):] if audio else None
    except RuntimeError as e:
        report['errors'].append(str(e))
    if audio:
        try:
            report['audio_scan']=audio_scan(path)
            report['coverage']['digital_clipping']='measured'
            if report['audio_scan']['clipping_candidate']:
                report['candidates']['digital_clipping']=report['audio_scan']
            if report['audio_scan']['invalid_samples']:
                report['errors'].append('Non-finite decoded audio samples')
        except (ValueError,RuntimeError,OSError) as e:
            report['errors'].append(str(e))
    else:
        report['coverage']['digital_clipping']='no_audio'
    if args.transcript:
        try:
            data=json.loads(Path(args.transcript).read_text(encoding='utf8'))
            if data.get('input_media') != file_identity(path):
                raise ValueError('Transcript is not bound to this unchanged render; transcribe the final file again')
            if not isinstance(data.get('segments'),list):
                raise ValueError('Transcript is missing segments')
            report['render_transcript']=str(Path(args.transcript).resolve())
            report['coverage']['render_transcript']='available_not_reviewed'
        except (ValueError,OSError) as e:
            report['errors'].append(str(e))
    if args.dense_fps:
        try:
            report['dense_evidence']=filmstrip(path,out/'dense',fps=args.dense_fps)
            report['coverage']['dense_visual_review']='generated_not_reviewed'
        except (ValueError,RuntimeError,OSError) as e:
            report['errors'].append(str(e))
    else:
        report['coverage']['dense_visual_review']='not_generated'
    times = [min(duration/2,max(0,duration-.1))] + [duration*i/12 for i in range(12)]
    if tl:
        for c in tl['clips'][1:]:
            times += [max(0,c['start']-1/tl['fps']), c['start'], min(duration-.05,c['start']+1/tl['fps'])]
        for c in tl.get('captions', []) + tl.get('overlays', []):
            times += [c['start'], (c['start']+c['end'])/2, max(c['start'],c['end']-1/tl['fps'])]
    try:
        report['frames'] = frames(path, out/'frames', times)
    except (RuntimeError, ValueError) as e:
        report['errors'].append(str(e))
    report['status'] = 'FAIL' if report['errors'] else 'REVIEW_REQUIRED'
    save(out/'qa.json', report)
    print(json.dumps({'status':report['status'], 'report':str(out/'qa.json')}))
    return 2 if report['errors'] else 0


def normalize_whispercpp(raw):
    segments = []
    for segment in raw['transcription']:
        words = []
        for token in segment.get('tokens', []):
            text = token['text']
            if text.startswith('['):
                continue
            start, end = token['offsets']['from']/1000, token['offsets']['to']/1000
            if not text.startswith(' ') and words:
                words[-1]['text'] += text
                # Punctuation tokens often span the following pause. They must not
                # extend the spoken word into a cut or cause that word to disappear.
                if any(char.isalnum() for char in text):
                    words[-1]['end'] = end
            elif text.strip():
                words.append(dict(start=start,end=end,text=text.strip()))
        segments.append(dict(start=segment['offsets']['from']/1000,
                             end=segment['offsets']['to']/1000,text=segment['text'].strip(),words=words))
    return dict(language=raw.get('result',{}).get('language'),timeline='source',segments=segments,
                timing_note='ASR word times are approximate; inspect audio at edit boundaries.')


def transcribe(args):
    if args.backend == 'whispercpp':
        model = Path(args.model).expanduser().resolve()
        if not model.is_file():
            raise ValueError('whispercpp requires --model pointing to an existing ggml model file')
        cli = os.environ.get('WHISPER_CPP_PATH') or shutil.which('whisper-cli')
        if not cli:
            raise ValueError('Install whisper.cpp/whisper-cli or set WHISPER_CPP_PATH')
        with tempfile.TemporaryDirectory(prefix='video-transcribe-') as td:
            wav = Path(td)/'source.wav'
            run([exe('ffmpeg'),'-v','error','-nostdin','-i',Path(args.source).resolve(),
                 '-vn','-ac','1','-ar','16000',wav])
            run([cli,'-m',model,'-f',wav,'-l',args.language or 'auto','-ojf','-of',Path(td)/'words'])
            data = normalize_whispercpp(json.loads((Path(td)/'words.json').read_text()))
    else:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ValueError('Install optional faster-whisper or use --backend whispercpp with a local model')
        model = WhisperModel(args.model, device='cpu', compute_type='int8')
        segments, info = model.transcribe(args.source, language=args.language, word_timestamps=True)
        data = dict(language=info.language,timeline='source',segments=[])
        for segment in segments:
            data['segments'].append(dict(start=segment.start,end=segment.end,text=segment.text,
                words=[dict(start=w.start,end=w.end,text=w.word) for w in segment.words or []]))
    data['input_media']=file_identity(args.source)
    save(args.out, data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    for name in ('inspect','frames','filmstrip','transcribe','qa'):
        s = sub.add_parser(name)
        s.add_argument('source')
        s.add_argument('--out', required=True)
        if name=='frames':
            s.add_argument('--times', type=float, nargs='+')
        if name=='filmstrip':
            s.add_argument('--fps',type=float,default=4)
            s.add_argument('--start',type=float,default=0)
            s.add_argument('--end',type=float)
        if name=='transcribe':
            s.add_argument('--model', default='small')
            s.add_argument('--backend', choices=['faster-whisper','whispercpp'], default='faster-whisper')
            s.add_argument('--language', default=None)
        if name=='qa':
            s.add_argument('--timeline')
            s.add_argument('--transcript',help='Normalized transcript produced from this final file')
            s.add_argument('--dense-fps',type=float,default=4,help='Dense sampling rate (0 disables, default 4)')
    for name in ('plan','render'):
        s = sub.add_parser(name)
        s.add_argument('edit')
        s.add_argument('--out', required=True)
    a = p.parse_args()
    if a.command=='doctor':
        result = {'python':sys.version.split()[0]}
        for name in ('ffmpeg','ffprobe'):
            result[name] = exe(name)
        f, _ = run([exe('ffmpeg'), '-hide_banner', '-filters'])
        result['subtitle_filter'] = ' subtitles ' in f
        from importlib.util import find_spec
        result['faster_whisper'] = find_spec('faster_whisper') is not None
        result['whispercpp'] = os.environ.get('WHISPER_CPP_PATH') or shutil.which('whisper-cli')
        result['local_transcription'] = bool(result['faster_whisper'] or result['whispercpp'])
        print(json.dumps(result, indent=2))
    elif a.command=='inspect':
        save(a.out, probe(a.source))
    elif a.command=='plan':
        path = Path(a.edit).resolve()
        save(a.out, plan(json.loads(path.read_text(encoding='utf8')), path.parent))
    elif a.command=='render':
        render(a)
    elif a.command=='frames':
        d = float(probe(a.source)['format']['duration'])
        frames(a.source, a.out, a.times if a.times is not None else [d*i/12 for i in range(12)])
    elif a.command=='filmstrip':
        result=filmstrip(a.source,a.out,a.fps,a.start,a.end)
        print(json.dumps(dict(frames=len(result['frames']),sheets=len(result['sheets']))))
    elif a.command=='transcribe':
        transcribe(a)
    elif a.command=='qa':
        return qa(a)
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as e:
        print(f'Error: {e}', file=sys.stderr)
        sys.exit(2)
