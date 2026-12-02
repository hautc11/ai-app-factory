package dev.aifactory.starter.core

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.preferencesDataStore
import dev.aifactory.starter.data.settings.DataStoreSettingsRepository
import dev.aifactory.starter.data.settings.SettingsRepository
import dev.aifactory.starter.data.tasks.DataStoreTaskRepository
import dev.aifactory.starter.data.tasks.TaskRepository

/** One DataStore per file per process (DataStore requirement), created lazily by the delegate. */
private val Context.appDataStore: DataStore<Preferences> by preferencesDataStore(name = "app")

/**
 * Manual dependency container: enough for a single-module app and keeps the starter free of a DI framework.
 * Products that outgrow it can introduce Hilt later (architecture DEC). Everything here is local/offline.
 */
class AppContainer(context: Context) {
    private val dataStore = context.applicationContext.appDataStore

    val settingsRepository: SettingsRepository = DataStoreSettingsRepository(dataStore)

    // starter:task-repository (init_project.py --with-room swaps this line for RoomTaskRepository)
    val taskRepository: TaskRepository = DataStoreTaskRepository(dataStore)
}
