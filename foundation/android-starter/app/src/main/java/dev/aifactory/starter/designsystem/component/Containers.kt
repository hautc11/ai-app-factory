package dev.aifactory.starter.designsystem.component

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.ElevatedCard
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarDefaults
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import dev.aifactory.starter.designsystem.theme.AppTokens

/** Design system: Card. Elevated / filled / outlined is the theme treatment `card.style`. */
@Composable
fun AppCard(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    val style = AppTokens.components
    val shape = RoundedCornerShape(style.cardCorner)
    val inner: @Composable ColumnScope.() -> Unit = {
        Column(
            Modifier.fillMaxWidth().padding(AppTokens.spacing.insetMd),
            verticalArrangement = Arrangement.spacedBy(AppTokens.spacing.gapSm),
            content = content,
        )
    }
    when (style.cardStyle) {
        "elevated" -> ElevatedCard(modifier, shape = shape, content = inner)
        "outlined" -> OutlinedCard(modifier, shape = shape, content = inner)
        else -> Card(modifier, shape = shape, content = inner)
    }
}

/** Card with explicit variant, for the component showcase (screens use [AppCard] and the theme treatment). */
@Composable
fun AppCardVariant(
    variant: String,
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    val shape = RoundedCornerShape(AppTokens.components.cardCorner)
    val inner: @Composable ColumnScope.() -> Unit = {
        Column(
            Modifier.fillMaxWidth().padding(AppTokens.spacing.insetMd),
            verticalArrangement = Arrangement.spacedBy(AppTokens.spacing.gapSm),
            content = content,
        )
    }
    when (variant) {
        "elevated" -> ElevatedCard(modifier, shape = shape, content = inner)
        "outlined" -> OutlinedCard(modifier, shape = shape, content = inner)
        else -> Card(modifier, shape = shape, content = inner)
    }
}

/** Design system: List Item (1–3 lines). Divider is the theme treatment `listItem.divider`. */
@Composable
fun AppListItem(
    headline: String,
    modifier: Modifier = Modifier,
    supporting: String? = null,
    leadingIcon: ImageVector? = null,
    trailing: (@Composable () -> Unit)? = null,
    showDivider: Boolean = true,
    onClick: (() -> Unit)? = null,
    role: Role? = null,
) {
    val style = AppTokens.components
    Column(modifier) {
        ListItem(
            headlineContent = { Text(headline) },
            // Whole-row target (M3 list pattern): a checkbox/switch inside a clickable row is display-only
            // (onClick = null), so it adds no extra 48dp target and the row keeps the DS height.
            modifier = Modifier
                .then(if (onClick != null) Modifier.clickable(role = role, onClick = onClick) else Modifier)
                .heightIn(min = style.listItemOneLineHeight),
            supportingContent = supporting?.let { { Text(it) } },
            leadingContent = leadingIcon?.let { { Icon(it, contentDescription = null) } },
            trailingContent = trailing,
        )
        if (showDivider) {
            when (style.listDivider) {
                "inset" -> HorizontalDivider(Modifier.padding(start = 16.dp), color = MaterialTheme.colorScheme.outlineVariant)
                "full" -> HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                else -> Unit
            }
        }
    }
}

/** Design system: Top App Bar. Start or center alignment is the theme treatment `topAppBar.alignment`. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppTopAppBar(
    title: String,
    modifier: Modifier = Modifier,
    navigationIcon: @Composable () -> Unit = {},
    actions: @Composable RowScope.() -> Unit = {},
    centered: Boolean = AppTokens.components.topAppBarAlignment == "center",
    windowInsets: WindowInsets = TopAppBarDefaults.windowInsets,
) {
    if (centered) {
        CenterAlignedTopAppBar({ Text(title) }, modifier, navigationIcon, actions, windowInsets = windowInsets)
    } else {
        TopAppBar({ Text(title) }, modifier, navigationIcon, actions, windowInsets = windowInsets)
    }
}

/** One destination of [AppNavigationBar]. */
data class AppNavItem(val label: String, val icon: ImageVector, val selected: Boolean, val onClick: () -> Unit)

/**
 * Design system: Navigation Bar (compact windows). Indicator treatment: `pill` is the M3 indicator;
 * `rounded` / `underline` are approximated by hiding the pill and coloring the active icon (see README limits).
 */
@Composable
fun AppNavigationBar(
    items: List<AppNavItem>,
    modifier: Modifier = Modifier,
    windowInsets: WindowInsets = NavigationBarDefaults.windowInsets,
) {
    val pill = AppTokens.components.navIndicator == "pill"
    NavigationBar(modifier, windowInsets = windowInsets) {
        items.forEach { item ->
            NavigationBarItem(
                selected = item.selected,
                onClick = item.onClick,
                icon = { Icon(item.icon, contentDescription = null) },
                label = { Text(item.label) },
                colors = if (pill) {
                    NavigationBarItemDefaults.colors()
                } else {
                    NavigationBarItemDefaults.colors(
                        indicatorColor = Color.Transparent,
                        selectedIconColor = MaterialTheme.colorScheme.primary,
                    )
                },
            )
        }
    }
}
