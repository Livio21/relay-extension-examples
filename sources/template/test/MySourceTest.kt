package org.example.template

import org.junit.Assert.assertEquals
import org.junit.Test

/** Relay's own limits are checked for every source already. Test how you read your service's answers here. */
class MySourceTest {
    @Test
    fun emptySearchFindsNothing() {
        assertEquals(0, MySource().search("title: ", 1).tracks.size)
    }
}
