package org.example.shared

import java.net.HttpURLConnection
import java.net.URI
import java.net.URLEncoder

/** Code that every source can use. It is compiled into each extension that needs it. */

private const val MAX_RESPONSE_CHARS = 2_000_000

/** Relay gives a whole search ten seconds, so a single request has to give up before that. */
private const val TIMEOUT_MS = 8_000

/** Reads one page or API answer over HTTPS, and stops if it is an error or too large. */
fun fetchText(url: String, headers: Map<String, String>): String {
    require(url.startsWith("https://")) { "Requests must use HTTPS." }
    val connection = URI(url).toURL().openConnection() as HttpURLConnection
    connection.connectTimeout = TIMEOUT_MS
    connection.readTimeout = TIMEOUT_MS
    for ((name, value) in headers) connection.setRequestProperty(name, value)
    return try {
        // Relay shows this message, and slows down by itself when it says HTTP 429.
        check(connection.responseCode in 200..299) { "${connection.url.host} returned HTTP ${connection.responseCode}" }
        connection.inputStream.bufferedReader().use { reader ->
            val buffer = CharArray(8_192)
            val content = StringBuilder()
            while (true) {
                val count = reader.read(buffer)
                if (count < 0) break
                check(content.length + count <= MAX_RESPONSE_CHARS) { "The answer was too large" }
                content.append(buffer, 0, count)
            }
            content.toString()
        }
    } finally {
        connection.disconnect()
    }
}

/** Makes text safe to put in a web address. */
fun String.encoded(): String = URLEncoder.encode(this, "UTF-8")

/** Relay writes `title:`, `artist:` or `album:` in front of a search in one field. */
fun String.withoutFieldPrefix(): String =
    if (listOf("title:", "artist:", "album:").any { startsWith(it, ignoreCase = true) }) substringAfter(':') else this
