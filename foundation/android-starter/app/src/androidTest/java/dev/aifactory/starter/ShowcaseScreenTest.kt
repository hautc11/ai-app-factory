package dev.aifactory.starter

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.assertIsOff
import androidx.compose.ui.test.assertIsOn
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import dev.aifactory.starter.feature.showcase.ShowcaseScreen
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Compose UI test: the showcase renders every core component, and interactive ones meet 48dp targets. */
@RunWith(AndroidJUnit4::class)
class ShowcaseScreenTest {
    @get:Rule val compose = createComposeRule()

    private val sections =
        listOf("button", "icon_button", "text_field", "selection", "chip", "card", "list_item", "top_app_bar", "navigation_bar", "color_roles", "typography")

    @Test fun everySectionIsPresent() {
        compose.setContent { ShowcaseScreen() }
        sections.forEach { s ->
            compose.onNodeWithTag("showcase_list").performScrollToNode(hasTestTag("section_$s"))
            compose.onNodeWithTag("section_$s").assertIsDisplayed()
        }
    }

    @Test fun interactiveComponentsHaveMinimumTouchTargets() {
        compose.setContent { ShowcaseScreen() }
        listOf("button_filled", "iconbutton_standard", "checkbox_on", "radio_selected", "switch_on", "chip_assist").forEach { tag ->
            compose.onNodeWithTag("showcase_list").performScrollToNode(hasTestTag(tag))
            // Touch bounds, not layout bounds: DS visuals may be 40dp (button, icon button) or 32dp (chip);
            // M3 minimumInteractiveComponentSize extends the touch area to 48dp (A11Y target rule).
            val node = compose.onNodeWithTag(tag).fetchSemanticsNode()
            val minPx = with(compose.density) { 48.dp.toPx() } - 0.5f
            val touch = node.touchBoundsInRoot
            assertTrue("$tag touch target ${touch.width}x${touch.height}px < 48dp", touch.width >= minPx && touch.height >= minPx)
        }
    }

    @Test fun statesAreExposedToAccessibility() {
        compose.setContent { ShowcaseScreen() }
        compose.onNodeWithTag("button_filled_disabled").assertIsNotEnabled()
        compose.onNodeWithTag("showcase_list").performScrollToNode(hasTestTag("switch_on"))
        compose.onNodeWithTag("switch_on").assertIsOn().performClick().assertIsOff()
    }
}
