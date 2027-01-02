# My Study Buddy

A non-commercial study companion built on
[DeepTutor](https://github.com/HKUDS/DeepTutor) (Apache License 2.0, see `LICENSE`).
It is not affiliated with or endorsed by the DeepTutor project.

## What is different from DeepTutor

DeepTutor's own files are not edited in this repository. `apply.py` makes these
changes when the app is built:

- logos and icons in `web/public`
- the front page with the login form (`login/`), in place of DeepTutor's login page;
  the buddies wave once and then keep working
- a first page (`start/`) that takes a student with one study buddy straight to it
- the product name in the registration page, page title, sidebar, chat and interface wording
- the name the tutor uses for itself in the English chat prompts
- a 5-minute login pause after 5 wrong passwords in a row (`login_limit.py`)
- a login cookie that other websites cannot use (`cookie_lax.py`)
- a study buddy is told which account is writing to it (`who_is_talking.py`)

Wording about DeepTutor's own releases and updates keeps the DeepTutor name.

## Building

A push to the `my-study-buddy` branch runs `.github/workflows/my-study-buddy.yml`,
which leaves the finished packages in that run's `my-study-buddy-packages` download.

To move to a new DeepTutor version, merge its release tag into this branch and
push. `apply.py` stops with a clear message if DeepTutor moved something it changes.

Never commit chats, study material, or API keys here: this repository is public.
