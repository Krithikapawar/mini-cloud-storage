import requests, os
API = os.getenv('API_URL','http://localhost:8000')
API_KEY = os.getenv('API_KEY','default_dev_key')
headers = {'x-api-key': API_KEY}
def upload_file(path):
    with open(path,'rb') as f:
        files = {'file': (os.path.basename(path), f)}
        r = requests.post(API + '/upload', files=files, headers=headers)
        print(r.status_code, r.text)
if __name__=='__main__':
    upload_file('sample.txt')
