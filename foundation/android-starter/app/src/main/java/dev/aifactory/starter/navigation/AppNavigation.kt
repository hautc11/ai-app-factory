package dev.aifactory.starter.navigation

import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.testTagsAsResourceId
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.navigation.NavDestination.Companion.hasRoute
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import dev.aifactory.starter.R
import dev.aifactory.starter.designsystem.component.AppNavItem
import dev.aifactory.starter.designsystem.component.AppNavigationBar
import dev.aifactory.starter.designsystem.icon.AppIcons
import dev.aifactory.starter.feature.settings.SettingsRoute
import dev.aifactory.starter.feature.showcase.ShowcaseScreen
import dev.aifactory.starter.feature.tasks.TasksRoute
import kotlinx.serialization.Serializable
import kotlin.reflect.KClass

/** Type-safe destinations (Navigation Compose 2.8+). Arguments go in the route classes as properties. */
@Serializable data object TasksDestination

@Serializable data object ShowcaseDestination

@Serializable data object SettingsDestination

private data class TopLevel(val route: Any, val type: KClass<*>, val label: Int, val icon: ImageVector)

private val topLevel =
    listOf(
        TopLevel(TasksDestination, TasksDestination::class, R.string.nav_tasks, AppIcons.Tasks),
        TopLevel(ShowcaseDestination, ShowcaseDestination::class, R.string.nav_showcase, AppIcons.Components),
        TopLevel(SettingsDestination, SettingsDestination::class, R.string.nav_settings, AppIcons.Settings),
    )

/**
 * App shell: bottom navigation (compact windows) + NavHost. Top-level tabs keep their back stack and state
 * (saveState / restoreState). Medium/expanded windows should switch the bar to a NavigationRail
 * (accessibility-and-layout.md); kept out of the starter to stay small.
 */
@OptIn(ExperimentalComposeUiApi::class)
@Composable
fun StarterApp() {
    val nav = rememberNavController()
    val entry by nav.currentBackStackEntryAsState()
    Scaffold(
        modifier = Modifier.semantics { testTagsAsResourceId = true },
        // Insets: each screen's top app bar handles the status bar and the navigation bar handles the
        // system nav bar, so the outer scaffold pads only for the bar heights (no double status-bar inset).
        contentWindowInsets = WindowInsets(0),
        bottomBar = {
            AppNavigationBar(
                topLevel.map { dest ->
                    AppNavItem(
                        label = stringResource(dest.label),
                        icon = dest.icon,
                        selected = entry?.destination?.hasRoute(dest.type) == true,
                        onClick = {
                            nav.navigate(dest.route) {
                                popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                    )
                },
            )
        },
    ) { padding ->
        NavHost(nav, startDestination = TasksDestination, modifier = Modifier.fillMaxSize().padding(padding)) {
            composable<TasksDestination> { TasksRoute() }
            composable<ShowcaseDestination> { ShowcaseScreen() }
            composable<SettingsDestination> { SettingsRoute() }
        }
    }
}
