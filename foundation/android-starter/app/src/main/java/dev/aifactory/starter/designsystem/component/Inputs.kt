package dev.aifactory.starter.designsystem.component

import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Checkbox
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.InputChip
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.material3.TriStateCheckbox
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.unit.dp
import dev.aifactory.starter.designsystem.icon.AppIcons
import dev.aifactory.starter.designsystem.theme.AppTokens

/**
 * Design system: Text Field. Outlined or filled is a theme treatment (`textField.style`), not a call-site
 * choice, so every screen of a product uses the same field style.
 */
@Composable
fun AppTextField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    supportingText: String? = null,
    errorText: String? = null,
    enabled: Boolean = true,
    singleLine: Boolean = true,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    keyboardActions: KeyboardActions = KeyboardActions.Default,
) {
    val style = AppTokens.components
    val shape = RoundedCornerShape(style.textFieldCorner)
    val isError = errorText != null
    val supporting: (@Composable () -> Unit)? =
        (errorText ?: supportingText)?.let { text -> { Text(text) } }
    val m = modifier.heightIn(min = style.textFieldHeight)
    if (style.textFieldStyle == "filled") {
        TextField(
            value = value, onValueChange = onValueChange, modifier = m, enabled = enabled,
            label = { Text(label) }, supportingText = supporting, isError = isError,
            singleLine = singleLine, keyboardOptions = keyboardOptions, keyboardActions = keyboardActions,
            shape = RoundedCornerShape(topStart = style.textFieldCorner, topEnd = style.textFieldCorner),
        )
    } else {
        OutlinedTextField(
            value = value, onValueChange = onValueChange, modifier = m, enabled = enabled,
            label = { Text(label) }, supportingText = supporting, isError = isError,
            singleLine = singleLine, keyboardOptions = keyboardOptions, keyboardActions = keyboardActions,
            shape = shape,
        )
    }
}

/** Design system: Checkbox (Unchecked / Checked / Indeterminate). Pass null [onClick] for read-only. */
@Composable
fun AppCheckbox(
    state: ToggleableState,
    onClick: (() -> Unit)?,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    if (state == ToggleableState.Indeterminate) {
        TriStateCheckbox(state, onClick, modifier, enabled)
    } else {
        Checkbox(state == ToggleableState.On, onClick?.let { { _: Boolean -> it() } }, modifier, enabled)
    }
}

@Composable
fun AppRadio(selected: Boolean, onClick: (() -> Unit)?, modifier: Modifier = Modifier, enabled: Boolean = true) {
    RadioButton(selected, onClick, modifier, enabled)
}

@Composable
fun AppSwitch(checked: Boolean, onCheckedChange: ((Boolean) -> Unit)?, modifier: Modifier = Modifier, enabled: Boolean = true) {
    Switch(checked, onCheckedChange, modifier, enabled = enabled)
}

/** Design system: Chip / Assist · Filter · Input. Shape comes from the theme treatment (`chip.shape`). */
enum class AppChipVariant { Assist, Filter, Input }

@Composable
fun AppChip(
    label: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    variant: AppChipVariant = AppChipVariant.Assist,
    selected: Boolean = false,
    enabled: Boolean = true,
) {
    val style = AppTokens.components
    val shape = RoundedCornerShape(style.chipCorner)
    val m = modifier.heightIn(min = style.chipHeight)
    when (variant) {
        AppChipVariant.Assist ->
            AssistChip(onClick, { Text(label) }, m, enabled, shape = shape)
        AppChipVariant.Filter ->
            FilterChip(
                selected, onClick, { Text(label) }, m, enabled, shape = shape,
                leadingIcon = if (selected) {
                    { Icon(AppIcons.Check, contentDescription = null, modifier = Modifier.heightIn(max = 18.dp)) }
                } else {
                    null
                },
            )
        AppChipVariant.Input ->
            InputChip(
                selected, onClick, { Text(label) }, m, enabled, shape = shape,
                trailingIcon = { Icon(AppIcons.Close, contentDescription = null, modifier = Modifier.heightIn(max = 18.dp)) },
            )
    }
}
