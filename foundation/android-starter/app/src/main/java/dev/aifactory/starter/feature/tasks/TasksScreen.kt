package dev.aifactory.starter.feature.tasks

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.text.input.ImeAction
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import dev.aifactory.starter.R
import dev.aifactory.starter.designsystem.component.AppButton
import dev.aifactory.starter.designsystem.component.AppCheckbox
import dev.aifactory.starter.designsystem.component.AppIconButton
import dev.aifactory.starter.designsystem.component.AppListItem
import dev.aifactory.starter.designsystem.component.AppTextField
import dev.aifactory.starter.designsystem.component.AppTopAppBar
import dev.aifactory.starter.designsystem.component.EmptyState
import dev.aifactory.starter.designsystem.component.ErrorState
import dev.aifactory.starter.designsystem.component.LoadingState
import dev.aifactory.starter.designsystem.icon.AppIcons
import dev.aifactory.starter.designsystem.theme.AppTokens

/** Route: wires the ViewModel (lifecycle-aware collection) to the stateless [TasksScreen]. */
@Composable
fun TasksRoute(viewModel: TasksViewModel = viewModel(factory = TasksViewModel.Factory)) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    TasksScreen(
        state = state,
        onDraftChange = viewModel::onDraftChange,
        onAdd = viewModel::onAdd,
        onToggle = viewModel::onToggle,
        onDelete = viewModel::onDelete,
        onRetry = viewModel::onRetry,
        onMessageShown = viewModel::onMessageShown,
    )
}

/** Stateless screen: easy to preview and to test with Compose UI tests. */
@Composable
fun TasksScreen(
    state: TasksUiState,
    onDraftChange: (String) -> Unit,
    onAdd: () -> Unit,
    onToggle: (dev.aifactory.starter.data.tasks.Task) -> Unit,
    onDelete: (dev.aifactory.starter.data.tasks.Task) -> Unit,
    onRetry: () -> Unit,
    onMessageShown: (Long) -> Unit,
) {
    val snackbar = remember { SnackbarHostState() }
    state.message?.let { msg ->
        val text = stringResource(msg.text)
        LaunchedEffect(msg.id) {
            snackbar.showSnackbar(text)
            onMessageShown(msg.id)
        }
    }
    val spacing = AppTokens.spacing
    Scaffold(
        topBar = { AppTopAppBar(stringResource(R.string.tasks_title)) },
        snackbarHost = { SnackbarHost(snackbar) },
        contentWindowInsets = WindowInsets(0),
    ) { padding ->
        LazyColumn(Modifier.fillMaxSize().padding(padding).testTag("tasks_list")) {
            item {
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = spacing.screenMarginCompact, vertical = spacing.gapSm),
                    horizontalArrangement = Arrangement.spacedBy(spacing.gapMd),
                    verticalAlignment = Alignment.Top,
                ) {
                    AppTextField(
                        value = state.draft,
                        onValueChange = onDraftChange,
                        label = stringResource(R.string.tasks_new_label),
                        supportingText = stringResource(R.string.tasks_new_supporting),
                        errorText = when (val e = state.draftError) {
                            DraftError.Blank -> stringResource(R.string.tasks_error_blank)
                            is DraftError.TooLong -> stringResource(R.string.tasks_error_too_long, e.max)
                            null -> null
                        },
                        modifier = Modifier.weight(1f).testTag("tasks_input"),
                        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                        keyboardActions = KeyboardActions(onDone = { onAdd() }),
                    )
                    AppButton(
                        stringResource(R.string.tasks_add), onAdd,
                        modifier = Modifier.padding(top = spacing.gapSm).testTag("tasks_add"),
                        leadingIcon = AppIcons.Add,
                    )
                }
            }
            when (val content = state.content) {
                TasksContent.Loading -> item { LoadingState() }
                TasksContent.Error -> item { ErrorState(stringResource(R.string.tasks_error_title), stringResource(R.string.tasks_retry), onRetry) }
                is TasksContent.Loaded ->
                    if (content.tasks.isEmpty()) {
                        item { EmptyState(stringResource(R.string.tasks_empty_title), stringResource(R.string.tasks_empty_body)) }
                    } else {
                        items(content.tasks, key = { it.id }) { task ->
                            AppListItem(
                                headline = task.title,
                                modifier = Modifier.testTag("task_${task.id}"),
                                trailing = {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        AppCheckbox(ToggleableState(task.done), onClick = null) // row is the toggle target
                                        AppIconButton(AppIcons.Delete, stringResource(R.string.tasks_delete), { onDelete(task) })
                                    }
                                },
                                onClick = { onToggle(task) },
                                role = Role.Checkbox,
                            )
                        }
                    }
            }
        }
    }
}
