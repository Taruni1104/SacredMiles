from pathlib import Path
from urllib.parse import urlparse
import json
import app

ROOT=Path(__file__).parents[1]

def test_story_catalogue_and_media_manifest():
    stories=json.loads((ROOT/'src/research/destination-stories.json').read_text())
    media=json.loads((ROOT/'src/research/story-media.json').read_text())
    snapshot=json.loads((ROOT/'src/research/offline-catalogue.json').read_text())
    ids={d['id'] for d in app.DESTINATIONS}
    assert len(stories)==35 and set(stories)==set(media)==ids
    assert snapshot['destinations']==app.DESTINATIONS
    assert snapshot['tripTypes']==app.TRIP_TYPES
    assert sum(x['status']=='available' for x in media.values())==22
    assert sum(x['status']=='audio_only' for x in media.values())==13
    assert sum(bool(x.get('audio')) for x in media.values())==35
    for id, story in stories.items():
        assert story['title'] and len(story['sections'])>=6 and sum(len(s['text'].split()) for s in story['sections'])>=200,id
        assert all(s['title'] and s['text'].strip() for s in story['sections']),id
        assert story['sources'] and all(urlparse(s['url']).scheme=='https' for s in story['sources']),id
        assert 'libfile_' not in json.dumps(story),id
        if media[id]['status']=='available':
            item=media[id]
            assert len(item['credits'])>=1
            assert all(c['license'] and urlparse(c['licenseUrl']).scheme=='https' and urlparse(c['url']).scheme=='https' and c['author'] for c in item['credits'])
            prefix='https://github.com/Taruni1104/SacredMiles/releases/download/story-media-v1/'
            for key in ('downloadVideo','downloadAudio','attributionUrl'):
                assert item[key].startswith(prefix),id
            for key in ('video','audio'):
                path=item[key]
                if path.startswith('/stories/'):
                    assert (ROOT/'public'/path[1:]).is_file(),id
                else:
                    assert path.startswith(prefix),id
            assert item['contentNote'],id
            if item.get('regional'):
                assert id=='mathura' and 'NOT Janmasthan or sanctum' in item['contentNote']
                assert item['videoAttributionUrl'].startswith(prefix) and item['videoDuration']!=item['audioDuration']
        elif media[id]['status']=='audio_only':
            item=media[id]
            prefix='https://github.com/Taruni1104/SacredMiles/releases/download/story-media-v1/'
            assert 'video' not in item and 'downloadVideo' not in item,id
            assert item['audio'].startswith(prefix) and item['downloadAudio'].startswith(prefix) and item['attributionUrl'].startswith(prefix),id
            assert item['contentNote'] and item['modifications'],id
        else:
            assert 'video' not in media[id] and 'audio' not in media[id],id

def test_public_pwa_assets_and_range_responses():
    if not (ROOT/'dist/sw.js').exists():
        import pytest
        pytest.skip("Run npm run build to test built frontend.")
    with app.app.test_client() as client:
        for path in ('/manifest.webmanifest','/sw.js','/offline.html','/icons/icon-192.png','/icons/icon-512.png','/icons/icon-maskable.png','/destinations/puri','/planner','/login'):
            assert client.get(path).status_code == 200,path
        for path in ('/stories/tirumala-story.mp4','/stories/tirumala-story.mp3','/stories/konark-documentary.mp4','/stories/haridwar-documentary.mp4'):
            resp=client.get(path,headers={'Range':'bytes=0-1023'})
            assert resp.status_code==206,path
            assert len(resp.data)==1024
            assert resp.headers.get('Content-Range','').startswith('bytes 0-1023/')
