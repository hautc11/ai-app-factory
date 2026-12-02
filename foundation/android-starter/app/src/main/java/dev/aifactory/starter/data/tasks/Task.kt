package dev.aifactory.starter.data.tasks

import kotlinx.serialization.Serializable

/** Sample domain model of the starter. Products replace the tasks feature with their own (P5). */
@Serializable
data class Task(
    val id: String,
    val title: String,
    val done: Boolean = false,
    val createdAt: Long,
)

/** Sample business rule: a title is trimmed and must be 1..[MAX_LENGTH] characters. */
object TaskRules {
    const val MAX_LENGTH = 80

    sealed interface TitleCheck {
        data class Valid(val title: String) : TitleCheck
        data object Blank : TitleCheck
        data class TooLong(val max: Int) : TitleCheck
    }

    fun checkTitle(raw: String): TitleCheck {
        val title = raw.trim()
        return when {
            title.isEmpty() -> TitleCheck.Blank
            title.length > MAX_LENGTH -> TitleCheck.TooLong(MAX_LENGTH)
            else -> TitleCheck.Valid(title)
        }
    }
}
