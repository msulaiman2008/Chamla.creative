# My Website

Put all the files in one folder, then:

    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000

- Test: `python -m unittest`
- Read contact messages: `flask --app app messages`
- Using Git: rename `gitignore.txt` to `.gitignore`
- Before going online: set a `SECRET_KEY` environment variable and use a production server
  (for example `pip install waitress`, then `waitress-serve app:app`). Add spam protection too.
