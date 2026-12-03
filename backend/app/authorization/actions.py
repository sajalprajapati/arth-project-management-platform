from enum import Enum


class ResourceType(str, Enum):
    PROJECT = "project"
    TASK = "task"


class Action(str, Enum):
    PROJECT_CREATE = "project:create"
    PROJECT_VIEW = "project:view"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"
    PROJECT_ADD_MEMBER = "project:add_member"
    PROJECT_REMOVE_MEMBER = "project:remove_member"
    PROJECT_VIEW_MEMBERS = "project:view_members"
    TASK_CREATE = "task:create"
    TASK_VIEW = "task:view"
    TASK_UPDATE = "task:update"
    TASK_DELETE = "task:delete"
    TASK_COMPLETE = "task:complete"
