package dev.aifactory.starter.designsystem.component

import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ElevatedButton
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FilledTonalIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedIconButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import dev.aifactory.starter.designsystem.theme.AppTokens

/** Design system: Button / Variant (components.md). Shape and height come from the theme treatment. */
enum class AppButtonVariant { Filled, Tonal, Outlined, Text, Elevated }

@Composable
fun AppButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    variant: AppButtonVariant = AppButtonVariant.Filled,
    enabled: Boolean = true,
    leadingIcon: ImageVector? = null,
) {
    val style = AppTokens.components
    val shape = RoundedCornerShape(style.buttonCorner)
    val padding =
        if (leadingIcon == null) {
            PaddingValues(horizontal = 24.dp)
        } else {
            PaddingValues(start = 16.dp, end = 24.dp)
        }
    // M3 enforces a 40dp minimum height; heightIn only enlarges it for 'comfortable' density.
    val m = modifier.heightIn(min = style.buttonHeight)
    val content: @Composable () -> Unit = {
        if (leadingIcon != null) {
            Icon(leadingIcon, contentDescription = null, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text)
    }
    when (variant) {
        AppButtonVariant.Filled ->
            Button(onClick, m, enabled, shape = shape, contentPadding = padding) { content() }
        AppButtonVariant.Tonal ->
            FilledTonalButton(onClick, m, enabled, shape = shape, contentPadding = padding) { content() }
        AppButtonVariant.Outlined ->
            OutlinedButton(onClick, m, enabled, shape = shape, contentPadding = padding) { content() }
        AppButtonVariant.Text ->
            TextButton(onClick, m, enabled, shape = shape, contentPadding = padding) { content() }
        AppButtonVariant.Elevated ->
            ElevatedButton(onClick, m, enabled, shape = shape, contentPadding = padding) { content() }
    }
}

/** Design system: Icon Button / Variant. Always has a content description (A11Y-05). */
enum class AppIconButtonVariant { Standard, Filled, Tonal, Outlined }

@Composable
fun AppIconButton(
    icon: ImageVector,
    contentDescription: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    variant: AppIconButtonVariant = AppIconButtonVariant.Standard,
    enabled: Boolean = true,
) {
    val shape = RoundedCornerShape(AppTokens.components.iconButtonCorner)
    val glyph: @Composable () -> Unit = { Icon(icon, contentDescription) }
    when (variant) {
        AppIconButtonVariant.Standard -> IconButton(onClick, modifier, enabled) { glyph() }
        AppIconButtonVariant.Filled -> FilledIconButton(onClick, modifier, enabled, shape = shape) { glyph() }
        AppIconButtonVariant.Tonal -> FilledTonalIconButton(onClick, modifier, enabled, shape = shape) { glyph() }
        AppIconButtonVariant.Outlined -> OutlinedIconButton(onClick, modifier, enabled, shape = shape) { glyph() }
    }
}
