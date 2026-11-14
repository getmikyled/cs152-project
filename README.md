1. Set up your environment using the terminal
   1. cd into the repo `cd ../../`
   2. `python -m venv venv`
   3. `venv/Scripts/activate`
   4. `pip install -r requirements.txt`

Run the website

1. Start the API from the project root:
   `python -m uvicorn src.api.app:app --host 127.0.0.1 --port 8001`
2. In a second terminal, start the React app:
   `cd frontend`
   `npm install`
   `npm run dev`
3. Open `http://127.0.0.1:5173`

The React dev server proxies `/api` to the FastAPI server on port 8001.