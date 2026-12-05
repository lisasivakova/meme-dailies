# Meme Dailies

Endless fresh memes. Swipe both ways like a photo gallery, tap ♥ to save, open the square button for your saved memes, "Save to Photos" to put one on your iPhone.

## Setup (once)
1. Settings → Pages → Source: **GitHub Actions**
2. Settings → Actions → General → Workflow permissions: **Read and write**
3. Actions → Meme feed → **Run workflow**, wait ~3 minutes until it's green
4. Open https://lisasivakova.github.io/meme-dailies/ in Safari → Share → Add to Home Screen

## Files
- index.html: the app
- manifest.json, icon.png, apple-touch-icon.png: Home Screen icon
- scripts/build_feed.py: collects fresh meme links every 3 hours
- .github/workflows/memes.yml: runs it and publishes the site
