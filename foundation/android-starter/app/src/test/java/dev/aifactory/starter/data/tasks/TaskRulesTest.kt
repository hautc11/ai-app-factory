package dev.aifactory.starter.data.tasks

import org.junit.Assert.assertEquals
import org.junit.Test

/** Unit level: business rules are pure functions (testing.md). */
class TaskRulesTest {
    @Test fun `blank or whitespace title is rejected`() {
        assertEquals(TaskRules.TitleCheck.Blank, TaskRules.checkTitle("   "))
    }

    @Test fun `title is trimmed`() {
        assertEquals(TaskRules.TitleCheck.Valid("Buy milk"), TaskRules.checkTitle("  Buy milk "))
    }

    @Test fun `title longer than the limit is rejected, limit itself is accepted`() {
        assertEquals(TaskRules.TitleCheck.TooLong(80), TaskRules.checkTitle("x".repeat(81)))
        assertEquals(TaskRules.TitleCheck.Valid("x".repeat(80)), TaskRules.checkTitle("x".repeat(80)))
    }

    @Test fun `codec round-trips and tolerates empty and unknown fields`() {
        val tasks = listOf(Task("a", "One", done = true, createdAt = 1), Task("b", "Two", createdAt = 2))
        assertEquals(tasks, TaskCodec.decode(TaskCodec.encode(tasks)))
        assertEquals(emptyList<Task>(), TaskCodec.decode(null))
        assertEquals(
            listOf(Task("a", "One", createdAt = 1)),
            TaskCodec.decode("""[{"id":"a","title":"One","createdAt":1,"futureField":true}]"""),
        )
    }
}
