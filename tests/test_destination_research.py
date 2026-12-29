from pathlib import Path
from urllib.parse import urlparse
import json
import app


def test_research_covers_every_catalogue_destination():
    data=json.loads((Path(__file__).parents[1]/'src/research/destination-research.json').read_text())
    assert set(data)=={d['id'] for d in app.DESTINATIONS}
    assert len(data)==35
    for id, record in data.items():
        for key in ('summary','history','significance','legends','nearby','hours','officialLink','sources','review'):
            assert key in record, (id,key)
        for key in ('summary','history','significance'):
            assert isinstance(record[key],str) and record[key].strip(), (id,key)
        assert record['review'].get('date') and record['review'].get('status'), id
        assert record['hours'].get('status'), id
        assert isinstance(record['legends'],list) and record['legends'],id
        assert isinstance(record['nearby'],list) and record['nearby'],id
        assert record['sources'],id
        for source in record['sources']:
            assert urlparse(source['url']).scheme=='https' and urlparse(source['url']).netloc, (id,source)
            assert source.get('publisher') and source.get('supports'), (id,source)
        official=record['officialLink']
        if official.get('url'):
            assert urlparse(official['url']).scheme=='https' and official.get('type'),id
        assert all('dakshineswarkalitemple.org' not in s['url'] for s in record['sources']),id
        assert 'dakshineswarkalitemple.org' not in str(official),id
