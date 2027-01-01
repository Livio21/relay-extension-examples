# Writing a source

A source answers Relay's questions about one music service: what can I browse, what matches this search, where is the audio for this song. Relay does everything else, from the library and the queue to playback and downloads.

## What is in a source

```
sources/my-radio/
  extension.json   its ID, name, main class and API level
  src/             Kotlin code
  test/            tests that run without a phone
```

| In `extension.json` | |
| --- | --- |
| `id` | Lowercase, with dots, such as `io.github.your_name.myradio`. Every part starts with a letter. Never change it after you publish, because it is how updates find the installed extension. |
| `name` | The name people see. |
| `entryClass` | The full name of your factory class. |
| `api` | `2`, unless people sign in with an account (see below). `getApiVersion()` must return the same number. |

Code in `shared/` can be used by every source. `fetchText` makes one HTTPS request with a time and size limit, and `encoded` makes text safe for a web address.

## Is the service a good fit?

Check these before you write code.

1. **Permission.** The service has the right to share the music, and its terms allow an app like yours to use it.
2. **One request finds songs.** Relay waits ten seconds for a search. If you need an extra request for each result, it will be too slow.
3. **Everything is HTTPS.** Relay refuses `http://` for audio and covers.
4. **The audio opens.** Take a real audio address from the service and try it. You want `200` and a type that starts with `audio/`.

```sh
curl -sL -o /dev/null -w '%{http_code} %{content_type}\n' "https://…"
```

## What Relay calls

Extend `BaseRelaySource`. Only the first three are required.

| Method | What to return |
| --- | --- |
| `getId()`, `getName()` | An ID that never changes, and the name people see. |
| `search(query, page)` | Songs that match. Pages start at 1. An empty query asks for your default view. A search in one field starts with `title:`, `artist:` or `album:`. |
| `getListings()`, `browse(listingId, page)` | Lists to browse without searching, such as "Popular". |
| `resolveStreamUrl(trackId)` | The audio address, asked for just before a song plays. |
| `resolveArtworkUrl(trackId)` | A cover, if search results don't have one. |
| `resolveDownloadUrl(trackId)` | A separate download address, if the service has one. |
| `getMediaRequestHeaders()` | Headers that the audio and covers need. |
| `getSettings()`, `applySettings(values)` | Choices people can change in Relay. |
| `applyQuality(quality)` | `high`, `medium` or `low`, if the service has several. |

Each song is a `RelaySourceTrack`. It needs an ID that stays the same, a title and an artist.

If the service gives a lasting audio address with its search results, put it in the song. If the address expires, pass `null` and return it from `resolveStreamUrl`, as the Audius example does.

Sources can also implement `RelaySourceSearch` to get the search words and the chosen field separately. That needs Relay 1.7.0 or later, and the source won't load on older versions.

## Limits

| | |
| --- | --- |
| Songs on a page | 100, with no repeated IDs |
| Search or browse | 10 seconds |
| Finding the audio address | 10 seconds |
| Listings | 24, with names up to 64 characters |
| Settings | 16 |
| Headers | 8, and only `User-Agent`, `Referer`, `Origin`, `Cookie`, `Authorization` and `Accept` |
| Android | Must run on Android 6 (API 23) |

`./gradlew build` checks the fixed limits for every source, so you don't write those tests yourself. Test how you read the service's answers, with a saved answer and no network. `sources/audius/test` shows how.

When something fails, throw an error with a short message, because Relay shows it. Don't return an empty page, which looks like there was nothing to find.

## Accounts and keys

Never put a password, secret key or token in the code. This repository is public, and anyone can open an APK.

- If each person needs their own key, ask for it with a `TEXT` setting.
- If people sign in through a browser, implement `RelaySourceAccount` and set `api` to `3`. Relay handles the sign-in and keeps the tokens. Register `relay://oauth/callback` with the service.
- If the service uses a code that people enter on its website, use `RelaySourceAccountSpec.deviceCode` and set `api` to `4`.

## Try it on a phone

Tests can't show that music plays. Publish your list, add it to Relay on a phone, then check that searching, browsing, covers, playing, skipping ahead and the second page all work.

## Publish without GitHub Actions

Every release needs a higher `versionCode` than the last one, or Android won't update the extension.

```sh
./gradlew build -PversionCode=5 -PversionName=1.0.5
python3 relay.py index v1.0.5
gh release create v1.0.5 build/release/*.apk
git add index.json index.json.sig repository.json
git commit -m "Publish v1.0.5"
git push
```

`index` writes `index.json` with the size and SHA-256 of every APK and the certificate that signed it, then signs the list. Relay checks all of it before it installs anything, so the files in the release must be the ones in `build/release`.

To put a button for your list on a website, link to `relay://add-repo?url=` followed by the encoded address of your `repository.json`.
