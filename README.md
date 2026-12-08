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
