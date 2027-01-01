# Relay extension examples

[Relay](https://github.com/Livio21/Relay) is a music player that can play from more places through extensions. This repository is a starting point for making your own and sharing them as a list that people add to Relay.

- `sources/audius` is a working example. It plays from [Audius](https://audius.co), where artists upload their own music.
- `sources/template` is an empty source to copy.

**You are responsible for the list you publish.** Only include sources that have the right to share their music, and follow the rules of the services they use. Relay doesn't review or approve lists made by other people.

## 1. Make your copy

Press **Use this template**, then **Create a new repository**, and make it public so Relay can read it. Download your copy to your computer.

If you forked it instead, open the **Actions** tab and turn workflows on, because GitHub switches them off in forks.

## 2. Build the example

GitHub builds every source each time you push. Open the **Actions** tab to see the result and download the APKs.

To build on your own computer, install JDK 17 and the Android SDK (Android Studio includes it), then run:

```sh
./gradlew build
```

## 3. Make your own source

1. Copy `sources/template` to a new folder in `sources`, such as `sources/my-radio`.
2. In its `extension.json`, change the name, and end the ID with a name of its own, such as `org.example.myradio`.
3. Fill in the three TODOs in `src/MySource.kt`.

[AUTHORING.md](AUTHORING.md) explains what Relay expects. Delete `sources/audius` if you don't want it in your list. The template itself is never published.

## 4. Make your keys

Your keys prove that the list and its extensions come from you. You need Python 3 and OpenSSL. On Windows, use Git Bash.

```sh
python3 relay.py setup your-name/your-repository
```

This makes a `keys` folder that Git ignores, and a `repository.json` that describes your list. It also replaces `org.example` in your IDs with your GitHub name.

Keep a private copy of `keys`. If you lose it, everyone has to remove your list and its extensions and add them again.

## 5. Publish

1. On GitHub, open **Settings > Secrets and variables > Actions** and press **New repository secret**. Name it `RELAY_KEYS` and paste everything in `keys/github-secret.txt`.
2. Commit your changes and push them to `main`.
3. Open **Actions > Publish** and press **Run workflow**.

GitHub builds your sources, signs them, puts them in a release and updates your list. Run it again whenever you want to publish a new version.

## 6. Add it to Relay

In Relay, open **Sources**, choose **add repository**, type `your-name/your-repository` and press **LOOK UP**. Compare the key with the one that this shows:

```sh
python3 relay.py check your-name/your-repository
```

Then trust the list and install from it. Anyone you give that name to can do the same.

GitHub can take about five minutes to show a new list everywhere.

## Licence

The code is under the [PolyForm Noncommercial License 1.0.0](LICENSE) and the documents are under [CC BY-NC-SA 4.0](LICENSE-DOCS), the same as Relay. You can use, change and share them for anything that isn't commercial.
