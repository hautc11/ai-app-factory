package dev.aifactory.starter.data.tasks.room

import androidx.room.Entity
import androidx.room.PrimaryKey
import dev.aifactory.starter.data.tasks.Task

/** Room table for [Task]. Kept separate from the domain model so the schema can evolve independently. */
@Entity(tableName = "tasks")
data class TaskEntity(
    @PrimaryKey val id: String,
    val title: String,
    val done: Boolean,
    val createdAt: Long,
)

fun TaskEntity.toTask() = Task(id = id, title = title, done = done, createdAt = createdAt)

fun Task.toEntity() = TaskEntity(id = id, title = title, done = done, createdAt = createdAt)
