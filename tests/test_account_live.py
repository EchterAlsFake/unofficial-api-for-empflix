"""Live EMPFlix account checks. Opt in with EMPFLIX_TEST_BRAVE=1."""

import os
from urllib.parse import urljoin, urlsplit

import pytest
from base_api import BaseCore, LoginFailed, make_iterator_config
from base_api.modules.config import RuntimeConfig
from base_api.modules.errors import PageFetchError
from selectolax.lexbor import LexborHTMLParser

from empflix_api import Channel, Client, Playlist, Profile, Video

pytestmark = pytest.mark.asyncio
SITE = "https://www.empflix.com"


@pytest.fixture(scope="module")
def cookies():
    if os.getenv("EMPFLIX_TEST_BRAVE") != "1":
        pytest.skip("Set EMPFLIX_TEST_BRAVE=1 to use a signed-in EMPFlix Brave session.")
    import browser_cookie3

    return browser_cookie3.brave(domain_name="empflix.com")


def live_core():
    config = RuntimeConfig()
    config.request_delay = 3
    return BaseCore(configuration=config)


async def read(stream):
    async with stream:
        return [result.unwrap() async for result in stream]


async def page(core, url, jar=None):
    assert url.startswith(SITE + "/")
    await core.enforce_delay()
    response = await core.session.get(url, cookies=jar, discard_cookies=True, allow_redirects=False)
    assert response.status_code == 200
    doc = LexborHTMLParser(response.content)
    if jar is not None:
        assert doc.css_first('a[href$="/logout"]')
    return doc


def ids(doc):
    return [node.attributes["data-vid"] for node in doc.css("main .video-list [data-vid]")]


@pytest.mark.parametrize(("path", "method"), [
    ("watch-later", "get_watch_later"),
    ("history", "get_history"),
    ("liked", "get_liked_videos"),
    ("favorite", "get_favorite_videos"),
])
async def test_video_lists(cookies, path, method):
    async with live_core() as core:
        client = Client(core)
        account = client.get_account(cookies)
        listing = getattr(account, method)
        url = f"{SITE}/account/video/{path}"
        for number in (1, 2):
            doc = await page(core, url if number == 1 else f"{url}?page=2", account.copy_session_cookies())
            videos = await read(listing(start_page=number))
            assert [video.video_id for video in videos] == ids(doc)
            assert all(isinstance(v, Video) and v.core is core and v.title for v in videos)
            if number == 1 and videos:
                first = videos[0]
                public = await client.get_video(first.url)
                assert str(public.video_id) == first.video_id
                assert public.video_qualities and public.direct_download_urls
                saved = {c.name: c.value for c in account.copy_session_cookies()}
                assert not any(saved.get(c.name) == c.value for c in core.session.cookies.jar)


async def test_playlists(cookies):
    async with live_core() as core:
        account = Client(core).get_account(cookies)
        jar = account.copy_session_cookies()
        doc = await page(core, SITE + "/account/playlist/index", jar)
        links = [n for n in doc.css("main tbody a[href]") if n.text(strip=True)]
        playlists = await read(account.get_playlists())
        assert [(p.url, p.name) for p in playlists] == [
            (urljoin(SITE, n.attributes["href"]), n.text(strip=True)) for n in links
        ]
        for playlist in playlists:
            assert isinstance(playlist, Playlist)
            assert playlist.playlist_id == urlsplit(playlist.url).path.split("/")[-1]
            detail = await page(core, playlist.url, jar)
            videos = await read(playlist.videos())
            assert [v.video_id for v in videos] == ids(detail)
            if not detail.css_first("main .pagination"):
                assert playlist.video_count == len(videos)
                assert not await read(playlist.videos(start_page=2))
        if playlists:
            account.clear_session()
            with pytest.raises(PageFetchError) as failure:
                await read(playlists[0].videos())
            assert isinstance(failure.value.original_error, LoginFailed)


async def test_subscriptions_and_uploads(cookies):
    async with live_core() as core:
        account = Client(core).get_account(cookies)
        doc = await page(core, SITE + "/account/subscribed", account.copy_session_cookies())
        creators = await read(account.get_subscriptions())
        expected = [(urljoin(SITE, a.attributes["href"]), a.text(strip=True)) for a in doc.css("main .row a.thumb")]
        assert [(c.url, c.name) for c in creators] == expected
        options = make_iterator_config(load_specific_sources=())
        for creator in creators:
            assert isinstance(creator, (Profile, Channel)) and creator.core is core
            for number in (1, 2):
                public = await page(core, f"{creator.url}?page={number}")
                videos = await read(creator.videos(iterator_config=options, start_page=number))
                assert [video.video_id for video in videos] == ids(public)


async def test_session_lifecycle(cookies):
    async with live_core() as core:
        client = Client(core)
        account = client.get_account(cookies)
        await account.verify_session()
        saved = account.copy_session_cookies()
        assert saved and all(c.secure and c.domain.lstrip(".") in {"www.empflix.com", "empflix.com"} for c in saved)
        account.clear_session()
        with pytest.raises(LoginFailed):
            await account.verify_session()
        await client.get_account({c.name: c.value for c in saved}).verify_session()
        assert not core.session.cookies


async def test_guest_cannot_read_account():
    async with live_core() as core:
        account = Client(core).get_account({"emp_session_token": "expired"})
        with pytest.raises(LoginFailed):
            await account.verify_session()
