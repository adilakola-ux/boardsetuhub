# BoardSetuHub — GitHub Actions Auto-Publish Setup Guide (Beginner-Friendly)

Everything is already built inside `C:\Users\ADILA\.gemini\antigravity\scratch\boardsetuhub\` with **14 ready-to-publish SEO posts (Days 9 to 15)** in `content/queue/` and `data/publish-queue.json`.

Once you complete these **3 one-time steps**, GitHub will automatically publish **2 posts per day** (9:00 AM IST & 6:00 PM IST) to **https://boardsetuhub.blogspot.com/** even when your PC is turned off!

---

## Step 1: Enable Blogger API & Generate Your OAuth Token (2 Minutes)
1. Open [Google Cloud Console — APIs & Services](https://console.cloud.google.com/apis/library/blogger.googleapis.com) (using the same project where your `GOOGLE_CLIENT_ID` was created) and click **Enable** on **Blogger API v3**.
2. On your Windows PC, open PowerShell/Terminal inside `boardsetuhub` and run:
   ```powershell
   python scripts/setup_blogger_oauth.py
   ```
   *(It automatically picks up your `GOOGLE_CLIENT_ID` & `GOOGLE_CLIENT_SECRET` from `budget-parivar/.env`!)*
3. Browser will open -> Sign in with **`adilakola@gmail.com`** -> Click **Allow**.
4. It saves `BLOGGER_CLIENT_ID`, `BLOGGER_CLIENT_SECRET`, and `BLOGGER_REFRESH_TOKEN` safely to your local `.env` (never committed to GitHub).

---

## Step 2: Upload This Folder to GitHub (`adilakola-ux/boardsetuhub`)
1. Go to **https://github.com/new** (signed in as `adilakola-ux`).
2. Repository name: **`boardsetuhub`** -> Public or Private (Public is great!) -> Click **Create repository**.
3. Upload all files from `C:\Users\ADILA\.gemini\antigravity\scratch\boardsetuhub\` *(make sure NOT to upload `downloads/` or `.env`!)* — OR if Git is installed, run:
   ```powershell
   git init
   git branch -M main
   git add .
   git commit -m "feat: add BoardSetuHub theme, content queue, and GitHub Actions auto-publisher"
   git remote add origin https://github.com/adilakola-ux/boardsetuhub.git
   git push -u origin main
   ```

---

## Step 3: Add 3 GitHub Secrets (2 Minutes)
1. Open your GitHub repo -> **Settings** -> **Secrets and variables** -> **Actions** -> **New repository secret**.
2. Add these 3 secrets from your local `.env` file:
   - `BLOGGER_CLIENT_ID`
   - `BLOGGER_CLIENT_SECRET`
   - `BLOGGER_REFRESH_TOKEN`
3. Go to the **Actions** tab on GitHub -> click **Daily Auto-Publish to Blogger** -> click **Run workflow** once to test!
   - From then on, GitHub automatically publishes **1 post at 9:00 AM IST** and **1 post at 6:00 PM IST** every single day until the queue finishes, and updates `data/publish-queue.json` automatically!
