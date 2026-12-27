import tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import main
class ApiTests(unittest.TestCase):
    def test_full_review_flow(self):
        with tempfile.TemporaryDirectory() as directory:
            main.DB=Path(directory)/'test.sqlite'
            with TestClient(main.app) as client:
                self.assertEqual(client.get('/').status_code,200)
                summary=client.get('/api/summary').json()
                self.assertEqual(summary['records'],185)
                self.assertGreater(summary['open'],0)
                row=next(x for x in client.get('/api/records').json() if x['review']=='open')
                url='/api/records/'+row['id']+'/review'
                self.assertEqual(client.post(url,json={'note':'  '}).status_code,422)
                self.assertEqual(client.post(url,json={'note':'Verified in demo'}).status_code,200)
                self.assertEqual(client.post(url,json={'note':'Second review'}).status_code,409)
                self.assertEqual(client.get('/api/summary').json()['open'],summary['open']-1)
                self.assertEqual(client.get('/api/audit').json()[0]['record_id'],row['id'])
                self.assertIn('reference',client.get('/api/export').text)
if __name__=='__main__': unittest.main()
