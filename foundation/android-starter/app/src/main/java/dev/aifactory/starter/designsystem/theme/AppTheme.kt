package dev.aifactory.starter.designsystem.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable

/**
 * App-wide theme entry point. Values come from [GeneratedTheme.kt], which is generated from the canonical
 * design tokens (`tools/design-tokens/dstokens.py kotlin`); never edit colors or sizes by hand.
 * Dynamic color (Material You) is intentionally off: it would replace the product identity.
 */
@Composable
fun AppTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    FactoryDefaultTheme( // starter:theme-function
        brand = BrandFontFamily,
        plain = PlainFontFamily,
        darkTheme = darkTheme,
        content = content,
    )
}

/** Shortcuts to the factory extension tokens that Material 3 does not have. */
object AppTokens {
    val extendedColors: ExtendedColors
        @Composable @ReadOnlyComposable
        get() = LocalExtendedColors.current
    val spacing: Spacing
        @Composable @ReadOnlyComposable
        get() = LocalSpacing.current
    val components: ComponentStyle
        @Composable @ReadOnlyComposable
        get() = LocalComponentStyle.current
}
