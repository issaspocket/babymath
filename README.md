# Baby Math

Makes and uploads the daily videos for the [Baby Math](https://www.youtube.com/@BabyMathClub) YouTube channel.

- `recipes/` draws the videos (counting, addition, subtraction, math ideas, sensory) and holds the voice clips.
- `tools/make_day.py` renders one day's videos and their titles.
- `tools/upload.py` posts them to YouTube and files them in playlists.
- `.github/workflows/daily.yml` runs both every day.

The channel's home page and privacy policy are on the `gh-pages` branch.
