package dev.aifactory.starter.feature.showcase

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.unit.dp
import dev.aifactory.starter.R
import dev.aifactory.starter.designsystem.component.AppButton
import dev.aifactory.starter.designsystem.component.AppButtonVariant
import dev.aifactory.starter.designsystem.component.AppCardVariant
import dev.aifactory.starter.designsystem.component.AppCheckbox
import dev.aifactory.starter.designsystem.component.AppChip
import dev.aifactory.starter.designsystem.component.AppChipVariant
import dev.aifactory.starter.designsystem.component.AppIconButton
import dev.aifactory.starter.designsystem.component.AppIconButtonVariant
import dev.aifactory.starter.designsystem.component.AppListItem
import dev.aifactory.starter.designsystem.component.AppNavItem
import dev.aifactory.starter.designsystem.component.AppNavigationBar
import dev.aifactory.starter.designsystem.component.AppRadio
import dev.aifactory.starter.designsystem.component.AppSwitch
import dev.aifactory.starter.designsystem.component.AppTextField
import dev.aifactory.starter.designsystem.component.AppTopAppBar
import dev.aifactory.starter.designsystem.icon.AppIcons
import dev.aifactory.starter.designsystem.theme.AppTheme
import dev.aifactory.starter.designsystem.theme.AppTokens

/**
 * Design verification screen: every core component of the Master Design System (Figma page "Components")
 * plus color roles and the type scale, in the active theme. The "Dark" switch previews the other mode
 * without changing the app setting. Test tags (exposed as resource IDs) let tools locate each sample.
 */
@Composable
fun ShowcaseScreen() {
    val systemDark = isSystemInDarkTheme()
    var dark by rememberSaveable { mutableStateOf(systemDark) }
    AppTheme(darkTheme = dark) {
        Scaffold(
            topBar = {
                AppTopAppBar(
                    stringResource(R.string.showcase_title),
                    actions = {
                        Text("Dark", style = MaterialTheme.typography.labelLarge)
                        AppSwitch(dark, { dark = it }, Modifier.padding(horizontal = 12.dp).testTag("showcase_dark"))
                    },
                )
            },
            contentWindowInsets = WindowInsets(0),
        ) { padding ->
            LazyColumn(
                Modifier.fillMaxSize().padding(padding).testTag("showcase_list"),
                verticalArrangement = Arrangement.spacedBy(AppTokens.spacing.section),
            ) {
                item { Section("Button") { Buttons() } }
                item { Section("Icon Button") { IconButtons() } }
                item { Section("Text Field") { TextFields() } }
                item { Section("Selection") { SelectionControls() } }
                item { Section("Chip") { Chips() } }
                item { Section("Card") { Cards() } }
                item { Section("List Item") { ListItems() } }
                item { Section("Top App Bar") { TopBars() } }
                item { Section("Navigation Bar") { NavBar() } }
                item { Section("Color roles") { ColorRoles() } }
                item { Section("Typography") { TypeScale() } }
            }
        }
    }
}

@Composable
private fun Section(title: String, content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxWidth().padding(horizontal = AppTokens.spacing.screenMarginCompact).testTag("section_${title.lowercase().replace(' ', '_')}"),
        verticalArrangement = Arrangement.spacedBy(AppTokens.spacing.gapMd),
    ) {
        Text(title, style = MaterialTheme.typography.headlineSmall)
        content()
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Samples(content: @Composable () -> Unit) =
    FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) { content() }

@Composable
private fun Buttons() {
    AppButtonVariant.entries.forEach { v ->
        Samples {
            AppButton("Button", {}, Modifier.testTag("button_${v.name.lowercase()}"), variant = v)
            AppButton("Button", {}, variant = v, leadingIcon = AppIcons.Add)
            AppButton("Button", {}, Modifier.testTag("button_${v.name.lowercase()}_disabled"), variant = v, enabled = false)
        }
    }
}

@Composable
private fun IconButtons() {
    Samples {
        AppIconButtonVariant.entries.forEach { v ->
            AppIconButton(AppIcons.Placeholder, "${v.name} icon button", {}, Modifier.testTag("iconbutton_${v.name.lowercase()}"), variant = v)
        }
        AppIconButtonVariant.entries.forEach { v ->
            AppIconButton(AppIcons.Placeholder, "${v.name} disabled", {}, variant = v, enabled = false)
        }
    }
}

@Composable
private fun TextFields() {
    var text by rememberSaveable { mutableStateOf("Input text") }
    AppTextField(text, { text = it }, "Label", Modifier.fillMaxWidth().testTag("textfield_enabled"), supportingText = "Supporting text")
    AppTextField("Input text", {}, "Label", Modifier.fillMaxWidth().testTag("textfield_error"), errorText = "Error message")
    AppTextField("Input text", {}, "Label", Modifier.fillMaxWidth(), supportingText = "Supporting text", enabled = false)
}

@Composable
private fun SelectionControls() {
    var checked by rememberSaveable { mutableStateOf(true) }
    var radio by rememberSaveable { mutableIntStateOf(0) }
    var on by rememberSaveable { mutableStateOf(true) }
    Samples {
        AppCheckbox(ToggleableState.Off, {}, Modifier.testTag("checkbox_off"))
        AppCheckbox(if (checked) ToggleableState.On else ToggleableState.Off, { checked = !checked }, Modifier.testTag("checkbox_on"))
        AppCheckbox(ToggleableState.Indeterminate, {}, Modifier.testTag("checkbox_indeterminate"))
        AppCheckbox(ToggleableState.On, {}, enabled = false)
        AppRadio(radio == 0, { radio = 0 }, Modifier.testTag("radio_selected"))
        AppRadio(radio == 1, { radio = 1 }, Modifier.testTag("radio_unselected"))
        AppRadio(true, {}, enabled = false)
        AppSwitch(on, { on = it }, Modifier.testTag("switch_on"))
        AppSwitch(false, {}, Modifier.testTag("switch_off"))
        AppSwitch(true, {}, enabled = false)
    }
}

@Composable
private fun Chips() {
    var selected by rememberSaveable { mutableStateOf(true) }
    Samples {
        AppChip("Assist chip", {}, Modifier.testTag("chip_assist"))
        AppChip("Filter chip", { selected = !selected }, Modifier.testTag("chip_filter_selected"), AppChipVariant.Filter, selected = selected)
        AppChip("Filter chip", {}, Modifier.testTag("chip_filter"), AppChipVariant.Filter)
        AppChip("Input chip", {}, Modifier.testTag("chip_input"), AppChipVariant.Input)
        AppChip("Assist chip", {}, enabled = false)
    }
}

@Composable
private fun Cards() {
    listOf("elevated", "filled", "outlined").forEach { v ->
        AppCardVariant(v, Modifier.fillMaxWidth().testTag("card_$v")) {
            Text("Card title", style = MaterialTheme.typography.titleMedium)
            Text(
                "Supporting text that explains the card content in one or two lines.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End, verticalAlignment = Alignment.CenterVertically) {
                AppButton("Button", {}, variant = AppButtonVariant.Text)
                AppButton("Button", {})
            }
        }
    }
}

@Composable
private fun ListItems() {
    Surface(shape = RoundedCornerShape(AppTokens.components.cardCorner), tonalElevation = 0.dp) {
        Column {
            var listChecked by rememberSaveable { mutableStateOf(false) }
            AppListItem(
                "List item",
                Modifier.testTag("listitem_one"),
                leadingIcon = AppIcons.Placeholder,
                trailing = { AppCheckbox(ToggleableState(listChecked), onClick = null) },
                onClick = { listChecked = !listChecked },
                role = Role.Checkbox,
            )
            AppListItem("List item", Modifier.testTag("listitem_two"), supporting = "Supporting text", leadingIcon = AppIcons.Placeholder)
            AppListItem(
                "List item",
                Modifier.testTag("listitem_three"),
                supporting = "Supporting text that wraps onto a second line in the three-line layout.",
                leadingIcon = AppIcons.Placeholder,
            )
        }
    }
}

@Composable
private fun TopBars() {
    AppTopAppBar("Title", Modifier.testTag("topbar_start"), centered = false, windowInsets = WindowInsets(0),
        navigationIcon = { AppIconButton(AppIcons.Back, "Back", {}) },
        actions = { AppIconButton(AppIcons.Search, "Search", {}); AppIconButton(AppIcons.More, "More", {}) })
    AppTopAppBar("Title", Modifier.testTag("topbar_center"), centered = true, windowInsets = WindowInsets(0),
        navigationIcon = { AppIconButton(AppIcons.Back, "Back", {}) },
        actions = { AppIconButton(AppIcons.More, "More", {}) })
}

@Composable
private fun NavBar() {
    var selected by rememberSaveable { mutableIntStateOf(0) }
    val labels = listOf("Home", "Search", "Saved", "Profile")
    AppNavigationBar(
        labels.mapIndexed { i, l -> AppNavItem(l, AppIcons.Placeholder, i == selected) { selected = i } },
        Modifier.testTag("navbar"),
        windowInsets = WindowInsets(0), // inline sample: no system-bar padding
    )
}

@Composable
private fun ColorRoles() {
    val c = MaterialTheme.colorScheme
    val x = AppTokens.extendedColors
    val roles =
        listOf(
            "primary" to c.primary, "onPrimary" to c.onPrimary, "primaryContainer" to c.primaryContainer,
            "secondary" to c.secondary, "secondaryContainer" to c.secondaryContainer, "tertiary" to c.tertiary,
            "tertiaryContainer" to c.tertiaryContainer, "error" to c.error, "errorContainer" to c.errorContainer,
            "success" to x.success, "warning" to x.warning, "info" to x.info,
            "surface" to c.surface, "surfaceContainerLow" to c.surfaceContainerLow, "surfaceContainer" to c.surfaceContainer,
            "surfaceContainerHigh" to c.surfaceContainerHigh, "surfaceContainerHighest" to c.surfaceContainerHighest,
            "onSurface" to c.onSurface, "onSurfaceVariant" to c.onSurfaceVariant, "outline" to c.outline,
            "outlineVariant" to c.outlineVariant, "inverseSurface" to c.inverseSurface, "inversePrimary" to c.inversePrimary,
        )
    Samples {
        roles.forEach { (name, color) -> Swatch(name, color) }
    }
}

@Composable
private fun Swatch(name: String, color: Color) {
    Column(Modifier.width(96.dp).testTag("swatch_$name")) {
        Box(
            Modifier.fillMaxWidth().height(48.dp)
                .background(color, RoundedCornerShape(8.dp))
                .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(8.dp)),
        )
        Text(name, style = MaterialTheme.typography.labelSmall, modifier = Modifier.padding(top = 4.dp))
    }
}

@Composable
private fun TypeScale() {
    val t = MaterialTheme.typography
    listOf(
        "Display/Large" to t.displayLarge, "Display/Medium" to t.displayMedium, "Display/Small" to t.displaySmall,
        "Headline/Large" to t.headlineLarge, "Headline/Medium" to t.headlineMedium, "Headline/Small" to t.headlineSmall,
        "Title/Large" to t.titleLarge, "Title/Medium" to t.titleMedium, "Title/Small" to t.titleSmall,
        "Body/Large" to t.bodyLarge, "Body/Medium" to t.bodyMedium, "Body/Small" to t.bodySmall,
        "Label/Large" to t.labelLarge, "Label/Medium" to t.labelMedium, "Label/Small" to t.labelSmall,
    ).forEach { (name, style) ->
        Column {
            Text(name, style = t.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text("Distinct identity", style = style, maxLines = 1)
        }
    }
    Box(Modifier.size(1.dp))
}
