# ladyinitaly.com

The Lady in Italy website as plain files. No WordPress, no plugins, no database.
`build.py` turns the files in `content/` into the finished site in `dist/`.

## Publishing an article

1. **Images first.** Convert each image and note the paths it prints:

       python3 tools/add_image.py featured.jpg inline-1.jpg inline-2.jpg

2. **Write the article file.** Create `content/posts/<url-slug>.html`. The file name
   becomes the address: `content/posts/italy-in-spring.html` is published at
   `https://www.ladyinitaly.com/article/italy-in-spring/`.

   The top of the file is a short settings block, then the article HTML:

   ```
   ---
   title: 'Italy in Spring: 9 Places to Go Before the Crowds'
   description: 'One or two sentences for Google, about 150 characters.'
   date: '2026-12-15T08:00:00Z'
   categories:
   - travel-hacks
   featured: /media/uploads/2026/12/italy-in-spring-tuscany.webp
   featured_alt: 'Italy in spring: poppies on a Tuscan hillside'
   ---
   <p>Intro paragraph, 3 to 4 sentences with a clear stance.</p>
   <div class="key-takeaways" style="border:2px solid #b5651d;background:#fdf6ec;border-radius:8px;padding:20px 24px;margin:24px 0;">
   <h2>Key Takeaways</h2>
   <ul><li>…</li><li>…</li><li>…</li></ul>
   <p><em>How to cite this article:</em> McAlister, D. 2026. Lady In Italy. Title. https://www.ladyinitaly.com/article/slug/</p>
   </div>
   <h2>…</h2>
   <p>…</p>
   <figure class="wp-block-image"><img src="/media/uploads/2026/12/….webp" alt="keyword-rich alt text"></figure>
   <h2>Frequently Asked Questions</h2>
   <h3>Question?</h3>
   <p>Answer.</p>
   ```

   - `date` is when it goes live, in UTC (8am UTC is 1am Phoenix time).
     A date in the future means **scheduled**: the file can sit in the site and it
     appears on its own within the hour after that time.
   - Add `draft: true` to keep a post hidden no matter the date.
   - Categories use these names: europe, florence, food, midlife-reinvention, rome,
     suncare, travel-hacks, tuscany-regione, working-while-traveling.
   - Titles: 60 characters max, no " | Lady in Italy" on the end.
   - Every `<img>` needs alt text. The build tells you if something is off.

3. **Save it to GitHub** (commit and push). That's it. The table of contents, reading
   time, breadcrumbs, schema (article, breadcrumb, and FAQ when there's a
   "Frequently Asked Questions" section), sitemap, RSS feed, blog listing, category
   pages and the article counts on the home page are all made automatically.

## Images (how they get onto the site)

Every post needs its images before it goes live: one featured image (1600 wide) and the
inline images (1024 wide), each with alt text.

1. The images are made in Disa's Chrome on Higgsfield with the Unlimited model
   (https://higgsfield.ai/ai/image?model=seedream_v4_5&aspect_ratio=16:9, the button must
   read "Unlimited"). House style at the start of every prompt: "Photorealistic, warm
   Italian afternoon lighting, no people unless specified, natural authentic setting,
   rich but true-to-life color." Only about 8 jobs can wait in the queue at once.
2. Each finished image has an address like
   `https://d8j0ntlcm91z4.cloudfront.net/user_.../hf_<date>_<time>_<id>_min.webp`.
3. Add `{"url": <that address>, "dest": "media/uploads/<year>/<month>/<name>.webp", "width": 1600 or 1024}`
   to `tools/image-queue.json` and push. The "Fetch article images" action downloads,
   resizes and saves them into `media/uploads/` within a minute.

`staged/` holds finished articles that are waiting for images, plus `staged/images.json`
(every image each one needs, with its prompt, alt text and file name). See `staged/README.md`.
`tools/gdoc_to_post.py` turns an article Google Doc (Docs API JSON) into a post file.

## Checking a build on your computer

    pip install -r requirements.txt
    python3 build.py          # what is live right now
    python3 build.py --all    # include scheduled posts, to preview them
    cd dist && python3 -m http.server 8000   # then open http://localhost:8000

## Where things are

| Path | What it is |
|---|---|
| `content/posts/` | One file per article |
| `content/pages/` | Rome, Venice, Food, Dining, Walking, Sun Protection, Flora and Fauna, Travel Goodies, Italian Style Guide |
| `content/site.yml` | Site settings: the Ko-fi address for the "Buy me a coffee" links |
| `content/home.yml` | Home page text, the trip numbers, featured categories and FAQ |
| `content/categories.yml` | Category names, descriptions and cover images |
| `media/` | Images and the home page movie |
| `assets/site.css`, `assets/site.js` | The look and the small bits of interaction |
| `assets/legacy/` | Elementor styles, used only by the older Elementor-built posts and the Italian Style Guide |
| `_redirects` | Old WordPress addresses sent to their new homes |
| `.github/workflows/publish.yml` | Checks every hour for scheduled posts that have come due and publishes them |
| `.live-posts` | Made automatically: the list of posts that are live. Leave it alone |
| `staged/` | Finished articles waiting for their images (not live) |
| `tools/image-queue.json` | The list of images for the site to download |
