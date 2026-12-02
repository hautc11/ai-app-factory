package dev.aifactory.starter.data.tasks

import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.json.Json
import java.util.UUID

/**
 * Offline-first repository contract: the local store is the single source of truth; UI observes [tasks].
 * Writes throw on failure so the ViewModel can report them (error handling pattern).
 */
interface TaskRepository {
    val tasks: Flow<List<Task>>

    suspend fun add(title: String): Task

    suspend fun setDone(id: String, done: Boolean)

    suspend fun delete(id: String)
}

/** Pure JSON codec, unit-tested on the JVM. Unknown keys are ignored so older data keeps loading. */
object TaskCodec {
    private val json = Json { ignoreUnknownKeys = true }
    private val serializer = ListSerializer(Task.serializer())

    fun encode(tasks: List<Task>): String = json.encodeToString(serializer, tasks)

    fun decode(raw: String?): List<Task> = if (raw.isNullOrBlank()) emptyList() else json.decodeFromString(serializer, raw)
}

/**
 * Default implementation: a JSON list in Preferences DataStore. Good for small lists (hundreds of items).
 * For relational data, queries or large sets enable Room (`init_project.py --with-room`), which swaps in
 * RoomTaskRepository behind the same interface.
 */
class DataStoreTaskRepository(
    private val dataStore: DataStore<Preferences>,
    private val clock: () -> Long = System::currentTimeMillis,
    private val newId: () -> String = { UUID.randomUUID().toString() },
) : TaskRepository {
    private val key = stringPreferencesKey("tasks_json")

    override val tasks: Flow<List<Task>> =
        dataStore.data.map { prefs -> TaskCodec.decode(prefs[key]).sortedByDescending { it.createdAt } }

    override suspend fun add(title: String): Task {
        val task = Task(id = newId(), title = title, createdAt = clock())
        update { it + task }
        return task
    }

    override suspend fun setDone(id: String, done: Boolean) = update { list -> list.map { if (it.id == id) it.copy(done = done) else it } }

    override suspend fun delete(id: String) = update { list -> list.filterNot { it.id == id } }

    private suspend fun update(transform: (List<Task>) -> List<Task>) {
        dataStore.edit { prefs -> prefs[key] = TaskCodec.encode(transform(TaskCodec.decode(prefs[key]))) }
    }
}
