package org.example.template

import dev.relay.music.source.api.BaseRelaySource
import dev.relay.music.source.api.RelaySource
import dev.relay.music.source.api.RelaySourceApi
import dev.relay.music.source.api.RelaySourceFactory
import dev.relay.music.source.api.RelaySourceListing
import dev.relay.music.source.api.RelaySourcePage
import dev.relay.music.source.api.RelaySourceTrack
import org.example.shared.withoutFieldPrefix

/** Relay creates this class by the name in extension.json. */
class MySourceFactory : RelaySourceFactory {
    override fun getApiVersion() = RelaySourceApi.VERSION
    override fun createSources(): List<RelaySource> = listOf(MySource())
}

/** An empty source that builds and passes the checks. Fill in the three TODOs. */
class MySource : BaseRelaySource() {
    override fun getId() = "my-source"
    override fun getName() = "My source"

    /** What people can browse without searching. Return an empty list if there is nothing. */
    override fun getListings() = listOf(RelaySourceListing("popular", "Popular"))

    override fun browse(listingId: String, page: Int): RelaySourcePage {
        // TODO: ask your service for this listing. Pages start at 1.
        return songs(emptyList())
    }

    override fun search(query: String, page: Int): RelaySourcePage {
        val words = query.withoutFieldPrefix().trim()
        if (words.isEmpty()) return songs(emptyList())
        // TODO: ask your service for songs that match these words.
        // fetchText("https://…?q=${words.encoded()}&page=$page", headers) in shared/ makes the request.
        return songs(emptyList())
    }

    /** Called just before a song plays. */
    override fun resolveStreamUrl(trackId: String): String? {
        // TODO: return the https address of the audio for this song.
        return null
    }

    private fun songs(found: List<Song>) = RelaySourcePage(
        found.map { RelaySourceTrack(it.id, null, it.title, it.artist, it.album, it.durationMs, it.coverUrl) },
        found.size >= PAGE_SIZE,
    )
}

/** What Relay needs to know about a song. Only id, title and artist have to be there. */
class Song(
    val id: String,
    val title: String,
    val artist: String,
    val album: String? = null,
    val durationMs: Long? = null,
    val coverUrl: String? = null,
)

private const val PAGE_SIZE = 20
