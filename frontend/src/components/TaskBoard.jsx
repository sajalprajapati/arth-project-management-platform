import { useState } from "react";

import TaskCard from "./TaskCard";
import { TASK_STATUSES } from "../utils/constants";

export default function TaskBoard({
  tasks,
  onStatusChange,
  onDelete,
  canDeleteTask,
  busyTaskId,
  showProject = false,
}) {
  const [dragOverStatus, setDragOverStatus] = useState(null);

  function handleDragStart(event, task) {
    event.dataTransfer.setData("text/plain", String(task.id));
    event.dataTransfer.effectAllowed = "move";
  }

  function handleDrop(event, status) {
    event.preventDefault();
    setDragOverStatus(null);
    const taskId = Number(event.dataTransfer.getData("text/plain"));
    const task = tasks.find((item) => item.id === taskId);
    if (task && task.status !== status) onStatusChange(task, status);
  }

  return (
    <div className="board">
      {TASK_STATUSES.map((status) => {
        const columnTasks = tasks.filter((task) => task.status === status);
        return (
          <section
            key={status}
            className={`board-column${dragOverStatus === status ? " board-column-active" : ""}`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragOverStatus(status);
            }}
            onDragLeave={() => setDragOverStatus(null)}
            onDrop={(event) => handleDrop(event, status)}
          >
            <header className="board-column-header">
              <h3>{status}</h3>
              <span className="count">{columnTasks.length}</span>
            </header>

            <div className="board-column-body">
              {columnTasks.length === 0 ? (
                <p className="board-column-empty">Drop a task here</p>
              ) : (
                columnTasks.map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    draggable
                    showProject={showProject}
                    onDragStart={handleDragStart}
                    onStatusChange={onStatusChange}
                    onDelete={onDelete}
                    canDelete={canDeleteTask ? canDeleteTask(task) : false}
                    busy={busyTaskId === task.id}
                  />
                ))
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
