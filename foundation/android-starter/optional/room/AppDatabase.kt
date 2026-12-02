package dev.aifactory.starter.data.tasks.room

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase

/**
 * On-device database. Schemas are exported to app/schemas (ksp arg room.schemaLocation) and committed, so
 * every version bump ships a tested Migration. Never use fallbackToDestructiveMigration for user data.
 */
@Database(entities = [TaskEntity::class], version = 1, exportSchema = true)
abstract class AppDatabase : RoomDatabase() {
    abstract fun taskDao(): TaskDao

    companion object {
        fun build(context: Context): AppDatabase =
            Room.databaseBuilder(context.applicationContext, AppDatabase::class.java, "app.db").build()
    }
}
