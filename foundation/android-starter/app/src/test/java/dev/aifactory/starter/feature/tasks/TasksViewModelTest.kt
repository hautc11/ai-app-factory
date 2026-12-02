package dev.aifactory.starter.feature.tasks

import androidx.lifecycle.SavedStateHandle
import dev.aifactory.starter.R
import dev.aifactory.starter.data.tasks.Task
import dev.aifactory.starter.testing.FakeTaskRepository
import dev.aifactory.starter.testing.MainDispatcherRule
import kotlinx.coroutines.launch
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

/** ViewModel pattern tests: state, validation, error handling, retry, one-shot messages, saved state. */
class TasksViewModelTest {
    @get:Rule val main = MainDispatcherRule()

    /** Subscribes eagerly so WhileSubscribed stateIn starts and every update is visible at once. */
    @OptIn(ExperimentalCoroutinesApi::class)
    private fun TasksViewModel.collectIn(scope: TestScope) {
        scope.backgroundScope.launch(UnconfinedTestDispatcher(scope.testScheduler)) { uiState.collect {} }
    }

    private fun vm(repo: FakeTaskRepository, saved: SavedStateHandle = SavedStateHandle()) = TasksViewModel(repo, saved)

    @Test fun `loads tasks from the repository`() = runTest {
        val viewModel = vm(FakeTaskRepository(listOf(Task("1", "Existing", createdAt = 1))))
        viewModel.collectIn(this)
        val content = viewModel.uiState.value.content as TasksContent.Loaded
        assertEquals(listOf("Existing"), content.tasks.map { it.title })
    }

    @Test fun `adding a valid draft stores the trimmed title and clears the draft`() = runTest {
        val viewModel = vm(FakeTaskRepository())
        viewModel.collectIn(this)
        viewModel.onDraftChange("  Write spec  ")
        viewModel.onAdd()
        val state = viewModel.uiState.value
        assertEquals(listOf("Write spec"), (state.content as TasksContent.Loaded).tasks.map { it.title })
        assertEquals("", state.draft)
        assertNull(state.draftError)
    }

    @Test fun `blank draft shows a validation error and stores nothing`() = runTest {
        val viewModel = vm(FakeTaskRepository())
        viewModel.collectIn(this)
        viewModel.onDraftChange("   ")
        viewModel.onAdd()
        assertEquals(DraftError.Blank, viewModel.uiState.value.draftError)
        assertTrue((viewModel.uiState.value.content as TasksContent.Loaded).tasks.isEmpty())
    }

    @Test fun `write failure becomes a user message that is cleared once shown`() = runTest {
        val repo = FakeTaskRepository().apply { failWrites = true }
        val viewModel = vm(repo)
        viewModel.collectIn(this)
        viewModel.onDraftChange("Task")
        viewModel.onAdd()
        val message = viewModel.uiState.value.message!!
        assertEquals(R.string.tasks_save_failed, message.text)
        assertEquals("Task", viewModel.uiState.value.draft) // draft kept so the user can retry
        viewModel.onMessageShown(message.id)
        assertNull(viewModel.uiState.value.message)
    }

    @Test fun `read failure shows error state and retry recovers`() = runTest {
        val repo = FakeTaskRepository().apply { failReads = true }
        val viewModel = vm(repo)
        viewModel.collectIn(this)
        assertEquals(TasksContent.Error, viewModel.uiState.value.content)
        repo.failReads = false
        viewModel.onRetry()
        assertTrue(viewModel.uiState.value.content is TasksContent.Loaded)
    }

    @Test fun `draft is restored from saved state (process death)`() = runTest {
        val viewModel = vm(FakeTaskRepository(), SavedStateHandle(mapOf("draft" to "Unsaved")))
        viewModel.collectIn(this)
        assertEquals("Unsaved", viewModel.uiState.value.draft)
    }
}
