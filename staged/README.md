# Staged posts (not live)

Finished December 2026 articles, already converted for the site, waiting for their images.
Nothing in this folder is published: the site only builds `content/posts/`.

- `<slug>.html` is the ready post. Its `date` is its Content Calendar date.
- `images.json` lists every image each post needs: the prompt, the alt text, the file
  name it must have under `media/uploads/`, its width, and `source_url` (filled in once
  the image has been made on Higgsfield).

To publish one: make its images (Higgsfield, Unlimited model, 16:9), put each finished
image's address in `source_url`, copy those entries into `tools/image-queue.json` as
`{"url": source_url, "dest": file, "width": width}` and push. The "Fetch article images"
action saves them into `media/uploads/`. Once every image for the post is there, move
`staged/<slug>.html` to `content/posts/` and push. Never move a post before its images exist.
