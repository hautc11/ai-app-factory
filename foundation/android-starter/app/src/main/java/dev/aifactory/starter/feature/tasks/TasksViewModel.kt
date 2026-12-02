package dev.aifactory.starter.feature.tasks

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider.AndroidViewModelFactory.Companion.APPLICATION_KEY
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import dev.aifactory.starter.R
import dev.aifactory.starter.StarterApplication
import dev.aifactory.starter.core.UserMessage
import dev.aifactory.starter.data.tasks.Task
import dev.aifactory.starter.data.tasks.TaskRepository
import dev.aifactory.starter.data.tasks.TaskRules
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.onStart
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

/** Content part of the screen state: exactly one of loading / error / loaded. */
sealed interface TasksContent {
    data object Loading : TasksContent
    data object Error : TasksContent
    data class Loaded(val tasks: List<Task>) : TasksContent
}

sealed interface DraftError {
    data object Blank : DraftError
    data class TooLong(val max: Int) : DraftError
}

/** Immutable UI state rendered by [TasksScreen]. */
data class TasksUiState(
    val content: TasksContent = TasksContent.Loading,
    val draft: String = "",
    val draftError: DraftError? = null,
    val message: UserMessage? = null,
)

/**
 * UDF pattern: the screen sends events (functions), the ViewModel exposes one [StateFlow] of [TasksUiState].
 * - Data: observed from the repository (single source of truth), with loading/error and retry.
 * - Draft text: in [SavedStateHandle], so it survives process death.
 * - Write failures become a [UserMessage]; nothing is thrown at the UI.
 */
@OptIn(ExperimentalCoroutinesApi::class)
class TasksViewModel(
    private val repository: TaskRepository,
    private val savedState: SavedStateHandle,
) : ViewModel() {
    private val retry = MutableStateFlow(0)
    private val draftError = MutableStateFlow<DraftError?>(null)
    private val message = MutableStateFlow<UserMessage?>(null)

    private val content =
        retry.flatMapLatest {
            repository.tasks
                .map<List<Task>, TasksContent> { TasksContent.Loaded(it) }
                .onStart { emit(TasksContent.Loading) }
                .catch { emit(TasksContent.Error) }
        }

    val uiState: StateFlow<TasksUiState> =
        combine(content, savedState.getStateFlow(KEY_DRAFT, ""), draftError, message) { c, d, e, m ->
            TasksUiState(content = c, draft = d, draftError = e, message = m)
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), TasksUiState())

    fun onDraftChange(text: String) {
        savedState[KEY_DRAFT] = text
        draftError.value = null
    }

    fun onAdd() {
        when (val check = TaskRules.checkTitle(savedState.get<String>(KEY_DRAFT).orEmpty())) {
            TaskRules.TitleCheck.Blank -> draftError.value = DraftError.Blank
            is TaskRules.TitleCheck.TooLong -> draftError.value = DraftError.TooLong(check.max)
            is TaskRules.TitleCheck.Valid -> write(onSuccess = { savedState[KEY_DRAFT] = "" }) { repository.add(check.title) }
        }
    }

    fun onToggle(task: Task) = write { repository.setDone(task.id, !task.done) }

    fun onDelete(task: Task) = write(successMessage = R.string.tasks_deleted) { repository.delete(task.id) }

    fun onRetry() = retry.update { it + 1 }

    fun onMessageShown(id: Long) = message.update { if (it?.id == id) null else it }

    private fun write(
        successMessage: Int? = null,
        onSuccess: () -> Unit = {},
        block: suspend () -> Unit,
    ) {
        viewModelScope.launch {
            runCatching { block() }
                .onSuccess {
                    onSuccess()
                    successMessage?.let { message.value = UserMessage(it) }
                }.onFailure { message.value = UserMessage(R.string.tasks_save_failed) }
        }
    }

    companion object {
        private const val KEY_DRAFT = "draft"

        val Factory =
            viewModelFactory {
                initializer {
                    val app = this[APPLICATION_KEY] as StarterApplication
                    TasksViewModel(app.container.taskRepository, createSavedStateHandle())
                }
            }
    }
}
