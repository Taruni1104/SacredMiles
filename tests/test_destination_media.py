import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import app as sacredmiles
import destination_media

class DestinationMediaTests(unittest.TestCase):
    def test_every_destination_has_catalogue_episode(self):
        with patch.object(sacredmiles, 'PUBLIC_DEMO', True):
            client = sacredmiles.app.test_client()
            for record in sacredmiles.DESTINATIONS:
                with self.subTest(destination=record['id']):
                    r = client.get('/api/destination-media/' + record['id'])
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(r.json['title'], record['name'])
                    self.assertEqual(len(r.json['sections']), 3)
                    self.assertIn(record['description'], r.json['sections'][1]['text'])
                    self.assertIn('not official photography', r.json['disclaimer'])
            self.assertEqual(client.get('/api/destination-media/unknown').status_code, 404)
            self.assertEqual(client.get('/api/destination-media/tirupati/unsafe.zip').status_code, 404)

    @unittest.skipUnless(os.getenv('RUN_MEDIA_INTEGRATION_TESTS') == '1' and shutil.which('ffmpeg') and shutil.which('ffprobe'), 'Optional offline rendering integration test')
    def test_real_video_podcast_captions_and_range(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(destination_media, 'CACHE', Path(tmp)), patch.object(sacredmiles, 'PUBLIC_DEMO', True):
            client = sacredmiles.app.test_client()
            root='/api/destination-media/tirupati/'
            for filename, mime in [('audio.mp3','audio/mpeg'),('video.mp4','video/mp4'),('captions.vtt','text/vtt')]:
                with client.get(root+filename) as r:
                    self.assertEqual(r.status_code, 200)
                    self.assertTrue(r.content_type.startswith(mime))
                    self.assertGreater(len(r.data), 100)
            with client.get(root+'video.mp4',headers={'Range':'bytes=0-99'}) as r:
                self.assertEqual(r.status_code,206)
                self.assertEqual(len(r.data),100)
            media = next(Path(tmp).glob('*/video.mp4'))
            data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name','-of','json',str(media)],text=True))
            self.assertEqual({s['codec_type'] for s in data['streams']},{'video','audio'})
