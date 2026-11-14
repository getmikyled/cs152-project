1. Set up your environment using the terminal
   1. cd into the repo `cd ../../`
   2. `python -m venv venv`
   3. `venv/Scripts/activate`
   4. `pip install -r requirements.txt`

Run the website
python -m uvicorn src.api.app:app --host 127.0.0.1 --port 8001