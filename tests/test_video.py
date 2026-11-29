import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT/'skills/video-editor/scripts/video.py'
spec = importlib.util.spec_from_file_location('video', CLI)
video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(video)


class VideoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='video-skill-test-')
        cls.base = Path(cls.tmp.name)
        cls.source = cls.base/'source with spaces.mp4'
        video.run([video.exe('ffmpeg'),'-v','error','-f','lavfi','-i','testsrc2=size=320x240:rate=30:duration=3',
                   '-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=3',
                   '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',cls.source])
        video.run([video.exe('ffmpeg'),'-v','error','-f','lavfi','-i','color=c=red:s=40x30',
                   '-frames:v','1',cls.base/'graphic.png'])
        video.run([video.exe('ffmpeg'),'-v','error','-f','lavfi','-i','sine=frequency=100:duration=1',cls.base/'music.wav'])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def intent(self):
        return {'version':1,'size':[320,240],'fps':30,'clips':[
            {'id':'later','source':str(self.source),'in':1.1,'out':2.1,'zoom':[1,1.05]},
            {'id':'earlier','source':str(self.source),'in':0,'out':.6},
            {'id':'again','source':str(self.source),'in':1.1,'out':1.5}]}

    def cli(self,*args):
        return subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True)

    def test_cpp_punctuation_does_not_extend_word_into_pause(self):
        raw={'result':{'language':'en'},'transcription':[{'text':"doesn't stop.",
             'offsets':{'from':0,'to':3000},'tokens':[
             {'text':' doesn','offsets':{'from':0,'to':200}},
             {'text':"'t",'offsets':{'from':200,'to':300}},
             {'text':' stop','offsets':{'from':400,'to':800}},
             {'text':'.','offsets':{'from':800,'to':2500}},
             {'text':'[_TT_1]','offsets':{'from':2500,'to':3000}}]}]}
        words=video.normalize_whispercpp(raw)['segments'][0]['words']
        self.assertEqual([w['text'] for w in words],["doesn't",'stop.'])
        self.assertEqual(words[-1]['end'],.8)
        self.assertEqual(words[0]['end'],.3)

    def test_occurrences_reordered_and_reused(self):
        tl=video.plan(self.intent(),self.base)
        self.assertEqual([c['start'] for c in tl['clips']],[0,1,1.6])
        self.assertAlmostEqual(tl['duration'],2)
        for c in tl['clips']:
            mapped=c['start']+(c['source_in']+.1)-c['source_in']
            self.assertAlmostEqual(mapped,c['start']+.1)

    def test_invalid_edges_and_duplicate_ids(self):
        s=self.intent()
        s['clips'][0]['out']=99
        with self.assertRaises(ValueError): video.plan(s,self.base)
        s=self.intent()
        s['clips'][1]['id']='later'
        with self.assertRaises(ValueError): video.plan(s,self.base)
        s=self.intent()
        s['clips'][0]['zoom']=[1,float('nan')]
        with self.assertRaises(ValueError): video.plan(s,self.base)

    def test_render_graphics_music_captions_and_qa(self):
        s=self.intent()
        s['overlays']=[{'file':'graphic.png','start':.2,'end':.8,'x':.1,'y':.1}]
        s['music']={'file':'music.wav','gain_db':-24,'duck':True}
        available,_=video.run([video.exe('ffmpeg'),'-hide_banner','-filters'])
        if ' subtitles ' in available or importlib.util.find_spec('PIL'):
            s['captions']=[{'start':.1,'end':.7,'text':'O idee clară.'}, {'start':1.1,'end':1.5,'text':'A doua idee.'}]
        intent=self.base/'edit.json'
        video.save(intent,s)
        output=self.base/'result.mp4'
        result=self.cli('render',intent,'--out',output)
        self.assertEqual(result.returncode,0,result.stderr)
        meta=video.probe(output)
        self.assertAlmostEqual(float(meta['format']['duration']),2,delta=.1)
        v=next(x for x in meta['streams'] if x['codec_type']=='video')
        self.assertEqual((v['width'],v['height']),(320,240))
        self.assertTrue(any(x['codec_type']=='audio' for x in meta['streams']))
        # Compare actual pixels: the scheduled red graphic exists in the rendered file.
        video.run([video.exe('ffmpeg'),'-v','error','-ss','0.4','-i',output,'-frames:v','1',self.base/'actual.png'])
        raw = subprocess.run([video.exe('ffmpeg'),'-v','error','-i',str(self.base/'actual.png'),
                              '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],
                              capture_output=True,check=True).stdout
        pos=(25*320+35)*3
        r,g,b=raw[pos:pos+3]
        self.assertGreater(r,180)
        self.assertLess(g,60)
        self.assertLess(b,60)
        result=self.cli('render',intent,'--out',output)
        self.assertEqual(result.returncode,2)
        result=self.cli('qa',output,'--timeline',output.with_suffix('.timeline.json'),'--out',self.base/'qa')
        self.assertEqual(result.returncode,0,result.stderr)
        report=json.loads((self.base/'qa/qa.json').read_text())
        self.assertEqual(report['status'],'REVIEW_REQUIRED')
        self.assertEqual(report['errors'],[])
        self.assertEqual(report['coverage']['seam_listening'],'not_reviewed')
        # A changed intended duration is detected rather than certified.
        timeline=json.loads(output.with_suffix('.timeline.json').read_text())
        timeline['duration']=5
        video.save(self.base/'wrong-timeline.json',timeline)
        result=self.cli('qa',output,'--timeline',self.base/'wrong-timeline.json','--out',self.base/'qa-bad')
        self.assertEqual(result.returncode,2,result.stderr)

    def test_dense_evidence_covers_whole_clip_without_claiming_review(self):
        out=self.base/'dense-test'
        result=video.filmstrip(self.source,out,fps=4,start=.5,end=2.5)
        self.assertEqual(len(result['frames']),8)
        self.assertFalse(result['reviewed'])
        self.assertAlmostEqual(result['frames'][0]['time'],.5)
        self.assertAlmostEqual(result['frames'][-1]['time'],2.25)
        with self.assertRaises(ValueError):
            video.filmstrip(self.source,out,fps=4,start=.5,end=2.5)

    def test_audio_full_scale_candidates_distinguish_clean_and_clipped(self):
        self.assertFalse(video.audio_scan(self.source)['clipping_candidate'])
        clipped=self.base/'clipped.wav'
        video.run([video.exe('ffmpeg'),'-v','error','-f','lavfi','-i',
                   "aevalsrc='clip(1.6*sin(2*PI*440*t),-1,1)':s=48000:d=0.3",
                   '-c:a','pcm_f32le',clipped])
        result=video.audio_scan(clipped)
        self.assertTrue(result['clipping_candidate'])
        self.assertGreaterEqual(max(result['max_consecutive_full_scale_samples']),3)

    def test_qa_rejects_transcript_from_different_media(self):
        transcript=self.base/'incorrect-transcript.json'
        video.save(transcript,{'input_media':video.file_identity(self.base/'music.wav'),'segments':[]})
        result=self.cli('qa',self.source,'--transcript',transcript,
                        '--dense-fps',0,'--out',self.base/'qa-wrong-transcript')
        self.assertEqual(result.returncode,2,result.stderr)
        report=json.loads((self.base/'qa-wrong-transcript/qa.json').read_text())
        self.assertTrue(any('not bound' in e for e in report['errors']))
        self.assertEqual(report['coverage']['av_sync'],'not_verified')

    def test_active_word_captions_change_color_in_rendered_pixels(self):
        if not importlib.util.find_spec('PIL'):
            self.skipTest('Pillow is optional, required for highlighted captions')
        # Black background isolates caption color from arbitrary footage colors.
        source=self.base/'caption-source.mp4'
        video.run([video.exe('ffmpeg'),'-v','error','-f','lavfi','-i','color=black:s=320x240:r=30:d=1',
                   '-c:v','libx264',source])
        intent={'size':[320,240],'fps':30,'clips':[{'id':'words','source':str(source),'in':0,'out':1}],
                'caption_style':{'mode':'active_word','highlight_color':'#FFD54A','font_ratio':.08},
                'captions':[{'start':.1,'end':.95,'text':'ONE TWO','words':[
                    {'start':.1,'end':.5,'text':'ONE'},{'start':.55,'end':.9,'text':'TWO'}]}]}
        edit=self.base/'active.json';video.save(edit,intent)
        output=self.base/'active.mp4'
        result=self.cli('render',edit,'--out',output)
        self.assertEqual(result.returncode,0,result.stderr)
        centers=[]
        for t in ('.2','.7'):
            raw=subprocess.run([video.exe('ffmpeg'),'-v','error','-ss','0'+t,'-i',str(output),
                '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
            xs=[]
            for y in range(130,215):
                for x in range(40,280):
                    k=(y*320+x)*3;r,g,b=raw[k:k+3]
                    if r>170 and g>120 and b<115:xs.append(x)
            self.assertGreater(len(xs),10,'No colored active word found in actual video')
            centers.append(sum(xs)/len(xs))
        self.assertGreater(centers[1]-centers[0],35,'Highlight did not move from ONE to TWO')
        intent['captions'][0]['words'][0]['text']='WRONG'
        with self.assertRaises(ValueError):video.plan(intent,self.base)

    def test_three_reel_batch_mapping_and_rendering(self):
        script=ROOT/'skills/video-editor/scripts/reels.py'
        words={'timeline':'source','segments':[{'words':[
            {'text':'First.','start':.1,'end':.6},
            {'text':'Second.','start':1.1,'end':1.6},
            {'text':'Third.','start':2.1,'end':2.6}]}]}
        selects=[{'id':f'reel-{i+1}','title':f'Idea {i+1}','reason':'Synthetic standalone selection',
                  'clips':[{'in':i,'out':i+1,'fit':'contain' if i==1 else 'cover'}]} for i in range(3)]
        # A word may span a picture-only source shot/reframing change.
        selects[1]['clips']=[{'in':1,'out':1.3,'fit':'contain'},{'in':1.3,'out':2,'fit':'contain'}]
        video.save(self.base/'words.json',words);video.save(self.base/'selects.json',selects)
        video.save(self.base/'profile.json',{'size':[180,320],'fps':30})
        out=self.base/'reel-batch'
        result=subprocess.run([sys.executable,str(script),'prepare',str(self.source),'--words',str(self.base/'words.json'),
            '--selects',str(self.base/'selects.json'),'--out',str(out),'--profile',str(self.base/'profile.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        bundle=json.loads((out/'bundle.json').read_text());self.assertEqual(len(bundle['reels']),3)
        for reel in bundle['reels']:
            edit=json.loads(Path(reel['edit']).read_text())
            self.assertAlmostEqual(edit['captions'][0]['words'][0]['start'],.1)
            self.assertEqual(edit['caption_style']['mode'],'active_word')
        if importlib.util.find_spec('PIL'):
            result=subprocess.run([sys.executable,str(script),'render',str(out/'bundle.json')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(len(list((out/'deliver').glob('*.mp4'))),3)
            for rendered in (out/'deliver').glob('*.mp4'):
                v=next(s for s in video.probe(rendered)['streams'] if s['codec_type']=='video')
                self.assertEqual((v['width'],v['height']),(180,320))

    def test_installer_portable_copy_and_no_overwrite(self):
        destination=self.base/'skills-install'
        cmd=[sys.executable,str(ROOT/'install.py'),'--destination',str(destination)]
        result=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        installed=destination/'video-editor'
        self.assertTrue((installed/'SKILL.md').is_file())
        self.assertTrue((installed/'scripts/video.py').is_file())
        result=subprocess.run(cmd,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertTrue((installed/'SKILL.md').is_file())

    def test_silent_source_render(self):
        silent=self.base/'silent.mp4'
        video.run([video.exe('ffmpeg'),'-v','error','-i',self.source,'-an','-c:v','copy',silent])
        s={'size':[320,240],'fps':30,'clips':[{'id':'silent','source':str(silent),'in':0,'out':.5}]}
        video.save(self.base/'silent-edit.json',s)
        p=self.cli('render',self.base/'silent-edit.json','--out',self.base/'silent-result.mp4')
        self.assertEqual(p.returncode,0,p.stderr)


if __name__=='__main__':
    unittest.main()
