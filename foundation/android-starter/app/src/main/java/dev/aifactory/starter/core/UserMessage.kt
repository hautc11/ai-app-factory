package dev.aifactory.starter.core

import androidx.annotation.StringRes

/**
 * One-shot message for the UI (snackbar). Kept in UI state, not a Channel/SharedFlow, so it survives
 * configuration changes and is shown exactly once: the screen calls `onMessageShown(id)` after showing it.
 */
data class UserMessage(@param:StringRes val text: Int, val id: Long = System.nanoTime())
