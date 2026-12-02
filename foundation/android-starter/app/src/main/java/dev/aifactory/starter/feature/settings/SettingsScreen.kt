package dev.aifactory.starter.feature.settings

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider.AndroidViewModelFactory.Companion.APPLICATION_KEY
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import dev.aifactory.starter.R
import dev.aifactory.starter.StarterApplication
import dev.aifactory.starter.data.settings.SettingsRepository
import dev.aifactory.starter.data.settings.ThemeMode
import dev.aifactory.starter.designsystem.component.AppListItem
import dev.aifactory.starter.designsystem.component.AppRadio
import dev.aifactory.starter.designsystem.component.AppTopAppBar
import dev.aifactory.starter.designsystem.theme.AppTokens
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class SettingsViewModel(private val repository: SettingsRepository) : ViewModel() {
    val themeMode: StateFlow<ThemeMode> =
        repository.themeMode.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), ThemeMode.System)

    fun setThemeMode(mode: ThemeMode) {
        viewModelScope.launch { repository.setThemeMode(mode) }
    }

    companion object {
        val Factory =
            viewModelFactory {
                initializer { SettingsViewModel((this[APPLICATION_KEY] as StarterApplication).container.settingsRepository) }
            }
    }
}

@Composable
fun SettingsRoute(viewModel: SettingsViewModel = viewModel(factory = SettingsViewModel.Factory)) {
    val mode by viewModel.themeMode.collectAsStateWithLifecycle()
    SettingsScreen(mode, viewModel::setThemeMode)
}

@Composable
fun SettingsScreen(mode: ThemeMode, onModeChange: (ThemeMode) -> Unit) {
    val labels =
        mapOf(
            ThemeMode.System to R.string.settings_theme_system,
            ThemeMode.Light to R.string.settings_theme_light,
            ThemeMode.Dark to R.string.settings_theme_dark,
        )
    Scaffold(topBar = { AppTopAppBar(stringResource(R.string.settings_title)) }, contentWindowInsets = WindowInsets(0)) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).selectableGroup()) {
            Text(
                stringResource(R.string.settings_theme),
                style = MaterialTheme.typography.titleSmall,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(horizontal = AppTokens.spacing.screenMarginCompact, vertical = AppTokens.spacing.gapSm),
            )
            ThemeMode.entries.forEach { option ->
                AppListItem(
                    headline = stringResource(labels.getValue(option)),
                    // Whole row is the touch target; the radio itself is decorative (onClick = null).
                    modifier = Modifier
                        .selectable(selected = option == mode, onClick = { onModeChange(option) }, role = Role.RadioButton)
                        .testTag("theme_${option.name.lowercase()}"),
                    trailing = { AppRadio(selected = option == mode, onClick = null) },
                    showDivider = false,
                )
            }
        }
    }
}
