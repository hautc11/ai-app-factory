package dev.aifactory.starter.data.tasks.room

import dev.aifactory.starter.data.tasks.Task
import dev.aifactory.starter.data.tasks.TaskRepository
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.util.UUID

/** Room implementation of the same offline-first contract; screens and ViewModels do not change. */
class RoomTaskRepository(
    private val dao: TaskDao,
    private val clock: () -> Long = System::currentTimeMillis,
    private val newId: () -> String = { UUID.randomUUID().toString() },
) : TaskRepository {
    override val tasks: Flow<List<Task>> = dao.observeAll().map { rows -> rows.map { it.toTask() } }

    override suspend fun add(title: String): Task {
        val task = Task(id = newId(), title = title, createdAt = clock())
        dao.insert(task.toEntity())
        return task
    }

    override suspend fun setDone(id: String, done: Boolean) = dao.setDone(id, done)

    override suspend fun delete(id: String) = dao.delete(id)
}
