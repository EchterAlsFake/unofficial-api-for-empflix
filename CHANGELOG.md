# 2.2.0 — 2026-12-24

- Read duration in seconds and keep the listing badge in `advertised_quality`. Recognize both thumbnail link layouts and skip incomplete links before filtering duplicates.
- Requires `eaf-base-api>=5.1.0`.

# 2.1.0

- Connect with a signed-in EMPFlix browser cookie jar or a cookie mapping.
- Read Watch Later, History, Liked Videos and Favorite Videos as separate lists.
- Browse playlist contents and subscribed creators’ public uploads.
- Keep private session cookies isolated from public media requests and downloads.

# 2.0.0

Release 2.0.0

Update pagination handling, validation, and documentation.

Changes since 1.0.1:

```text
README.md          | 14 +++++++++++
 empflix_api/api.py | 70 ++++++++++++++++++++++++++++++++----------------------
 pyproject.toml     |  4 ++--
 3 files changed, 58 insertions(+), 30 deletions(-)
```

# Changelog

## 1.0.1 — 2026-10-27

- Resolve short and embedded video links to the full watch page so metadata and related videos are available.
- Return the correct profile, channel and pornstar types when resolving author links.
- Keep channel authors out of categories and tags, and parse abbreviated rating counts safely.
- Expose Sort and SortDate and support normal get_author() and get_pornstars() calls.
- Include the HTML fixtures used by the parser regression tests.
- Use the published `eaf-base-api>=4.2.5` dependency.

