package dev.aifactory.starter.testing

import dev.aifactory.starter.data.tasks.Task
import dev.aifactory.starter.data.tasks.TaskRepository
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.update

/** In-memory fake with switchable failures, shared by unit tests. */
class FakeTaskRepository(initial: List<Task> = emptyList()) : TaskRepository {
    private val state = MutableStateFlow(initial)
    var failReads = false
    var failWrites = false
    private var next = 0

    override val tasks: Flow<List<Task>> =
        flow {
            if (failReads) throw IllegalStateException("read failed")
            state.collect { emit(it) }
        }

    override suspend fun add(title: String): Task {
        if (failWrites) throw IllegalStateException("write failed")
        val task = Task(id = "t${next++}", title = title, createdAt = next.toLong())
        state.update { listOf(task) + it }
        return task
    }

    override suspend fun setDone(id: String, done: Boolean) {
        if (failWrites) throw IllegalStateException("write failed")
        state.update { list -> list.map { if (it.id == id) it.copy(done = done) else it } }
    }

    override suspend fun delete(id: String) {
        if (failWrites) throw IllegalStateException("write failed")
        state.update { list -> list.filterNot { it.id == id } }
    }
}
