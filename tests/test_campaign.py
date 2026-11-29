"""Pure local tests: fake media/QA, no real accounts or Metricool requests."""
import importlib.util
import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('campaign',ROOT/'skills/metricool-publish/scripts/campaign.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.media=self.base/'synthetic-media.mp4';self.media.write_bytes(b'test fixture, not actual publishable media')
        self.qa=self.base/'qa.json'
        self.qa_data={'media_sha256':c.sha(self.media),'technical':'passed','visual':'passed',
                      'transcript':'passed','audio_listening':'passed','av_sync':'passed'}
        c.write(self.qa,self.qa_data)
        self.path=self.base/'campaign.json';self.approval=self.base/'approval.json';self.ledger=self.base/'ledger.json'
        self.now=datetime(2030,1,1,8,tzinfo=timezone.utc)
        self.manifest={'version':1,'brand':{'id':'123','name':'Synthetic fixture brand'},'timezone':'Europe/Bucharest',
                       'posts':[{'id':'one-instagram','network':'instagram','kind':'REEL','media_file':str(self.media),
                                 'qa_review':str(self.qa),'text':'Descriere #unu #doi','scheduled_at':'2030-01-02T10:00:00+02:00'}]}
        c.write(self.path,self.manifest)

    def approve(self,**kwargs):
        return c.approve(self.path,self.approval,'SYNTHETIC TEST APPROVAL — not a user authorization','test-case',now=self.now,**kwargs)

    def test_missing_or_changed_approval_blocks_submission(self):
        with self.assertRaises(OSError):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)
        self.approve()
        self.manifest['posts'][0]['text']='Changed copy'
        c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'invalidated'):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)

    def test_changed_media_even_after_new_qa_invalidates_old_approval(self):
        self.approve();self.media.write_bytes(b'new media bytes')
        self.qa_data['media_sha256']=c.sha(self.media);c.write(self.qa,self.qa_data)
        with self.assertRaisesRegex(ValueError,'invalidated'):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)

    def test_duplicate_and_unknown_creations_cannot_retry_blindly(self):
        self.approve();intent=c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)
        self.assertEqual(intent['brand']['id'],'123')
        evidence=self.base/'timeout.json';c.write(evidence,{'simulated':'timeout; creation may have happened'})
        c.record(self.ledger,'one-instagram','unknown',evidence)
        with self.assertRaisesRegex(ValueError,'already claimed'):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)

    def test_scheduled_is_distinct_from_published_and_needs_remote_evidence(self):
        self.approve();c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)
        evidence=self.base/'readback.json';c.write(evidence,{'simulated_post_id':'post-123','status':'scheduled'})
        with self.assertRaisesRegex(ValueError,'remote post ID'):c.record(self.ledger,'one-instagram','scheduled',evidence)
        receipt=c.record(self.ledger,'one-instagram','scheduled',evidence,'post-123','https://example.invalid/planner/test')
        self.assertEqual(receipt['state'],'scheduled')
        self.assertEqual(receipt['evidence_sha256'],c.sha(evidence))

    def test_instagram_hashtag_limit(self):
        self.manifest['posts'][0]['text']=' '.join('#tag'+str(i) for i in range(6));c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'five hashtags'):c.validate(self.path)

    def test_stories_spacing_and_no_caption(self):
        a=self.manifest['posts'][0];a.update(kind='STORY',text='',scheduled_at='2030-01-02T10:00:00+02:00')
        b=dict(a,id='two-instagram',scheduled_at='2030-01-02T10:00:30+02:00')
        self.manifest['posts'].append(b);c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'one minute'):c.validate(self.path)
        b['scheduled_at']='2030-01-02T10:01:00+02:00';c.write(self.path,self.manifest)
        self.assertEqual(len(c.validate(self.path)['posts']),2)
        b['text']='Caption';c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'no caption'):c.validate(self.path)

    def test_qa_gaps_need_disclosure_and_explicit_acceptance(self):
        self.qa_data['av_sync']='not_verified';c.write(self.qa,self.qa_data)
        with self.assertRaisesRegex(ValueError,'Disclose'):c.validate(self.path)
        self.manifest['posts'][0]['limitations']=['av_sync'];c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'explicitly accept'):self.approve()
        self.approve(accept_limits=True)
        self.assertTrue(c.read(self.approval)['accepted_disclosed_limits'])

    def test_now_has_concrete_lead_and_short_expiry(self):
        self.manifest['posts'][0]['scheduled_at']='now';c.write(self.path,self.manifest);self.approve()
        intent=c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)
        self.assertEqual(c.date(intent['scheduled_at'],timezone.utc),self.now+timedelta(minutes=3))
        with self.assertRaisesRegex(ValueError,'expired'):
            c.claim(self.path,self.approval,self.base/'other-ledger.json','one-instagram',now=self.now+timedelta(minutes=16))

    def test_changed_destination_and_time_invalidate_approval(self):
        self.approve();self.manifest['brand']['id']='456';c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'invalidated'):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)
        self.manifest['brand']['id']='123';self.manifest['posts'][0]['scheduled_at']='2030-01-02T11:00:00+02:00';c.write(self.path,self.manifest)
        with self.assertRaisesRegex(ValueError,'invalidated'):c.claim(self.path,self.approval,self.ledger,'one-instagram',now=self.now)


if __name__=='__main__':unittest.main()
