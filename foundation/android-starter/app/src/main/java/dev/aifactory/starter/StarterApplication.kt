package dev.aifactory.starter

import android.app.Application
import dev.aifactory.starter.core.AppContainer

class StarterApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
