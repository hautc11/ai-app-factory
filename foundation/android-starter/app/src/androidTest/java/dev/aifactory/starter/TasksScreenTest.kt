package dev.aifactory.starter

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import dev.aifactory.starter.data.tasks.Task
import dev.aifactory.starter.designsystem.theme.AppTheme
import dev.aifactory.starter.feature.tasks.DraftError
import dev.aifactory.starter.feature.tasks.TasksContent
import dev.aifactory.starter.feature.tasks.TasksScreen
import dev.aifactory.starter.feature.tasks.TasksUiState
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Compose UI test of the stateless screen: each UI state renders, and events reach the callbacks. */
@RunWith(AndroidJUnit4::class)
class TasksScreenTest {
    @get:Rule val compose = createComposeRule()

    private fun render(state: TasksUiState, onAdd: () -> Unit = {}, onRetry: () -> Unit = {}, onToggle: (Task) -> Unit = {}) =
        compose.setContent {
            AppTheme(darkTheme = false) {
                TasksScreen(state, {}, onAdd, onToggle, {}, onRetry, {})
            }
        }

    @Test fun emptyStateIsShown() {
        render(TasksUiState(content = TasksContent.Loaded(emptyList())))
        compose.onNodeWithTag("state_empty").assertIsDisplayed()
    }

    @Test fun tasksAreListed() {
        render(TasksUiState(content = TasksContent.Loaded(listOf(Task("1", "Write spec", createdAt = 1)))))
        compose.onNodeWithText("Write spec").assertIsDisplayed()
    }

    @Test fun errorStateOffersRetry() {
        var retried = 0
        render(TasksUiState(content = TasksContent.Error), onRetry = { retried++ })
        compose.onNodeWithTag("state_error").assertIsDisplayed()
        compose.onNodeWithText("Try again").performClick()
        assertEquals(1, retried)
    }

    @Test fun validationErrorIsShownUnderTheField() {
        render(TasksUiState(content = TasksContent.Loaded(emptyList()), draftError = DraftError.Blank))
        compose.onNodeWithText("Enter a title").assertIsDisplayed()
    }

    @Test fun addButtonSendsEvent() {
        var added = 0
        render(TasksUiState(content = TasksContent.Loaded(emptyList())), onAdd = { added++ })
        compose.onNodeWithTag("tasks_add").performClick()
        assertEquals(1, added)
    }

    @Test fun tappingTheRowTogglesTheTask() {
        val task = Task("1", "Write spec", createdAt = 1)
        var toggled: Task? = null
        render(TasksUiState(content = TasksContent.Loaded(listOf(task))), onToggle = { toggled = it })
        compose.onNodeWithText("Write spec").performClick()
        assertEquals(task, toggled)
    }
}
