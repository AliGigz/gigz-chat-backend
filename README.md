# Gigz Chat Backend

Gigz Chat Backend is a Django REST API and WebSocket backend for chat applications. It provides user accounts, private and public chats, groups and channels, messaging with media and scheduled delivery, presence, and real-time notifications.

It is intended to be used with any frontend that can make HTTP requests and connect to WebSockets.

## Features

- JWT authentication
- Private, group, and channel chats
- User profiles and chat profile images
- Text, image, and video messages
- Message replies, editing, deletion, read status, and scheduling
- Chat membership and admin management
- Elasticsearch message search
- Real-time chat events and online presence over WebSockets
- OpenAPI schema, Swagger UI, and ReDoc

## Stack

- Python and Django
- Django REST Framework
- Django Channels and Daphne
- PostgreSQL
- Redis
- Celery
- Elasticsearch

## Run locally with Docker Compose

### Requirements

- Docker
- Docker Compose

### Configure the environment

```bash
cp .env.example .env
```

Set a secure `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env`. The example file includes the remaining settings and local defaults.

### Start the services

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`. Compose starts PostgreSQL, Redis, Elasticsearch, the Django ASGI server, and a Celery worker.

To stop the services:

```bash
docker compose down
```

To stop services and delete persisted volumes:

```bash
docker compose down -v
```

> `docker compose down -v` deletes the Compose-managed database, Redis, Elasticsearch, media, and static-file volumes.

## API documentation

- Swagger UI: `http://localhost:8000/api/schema/swagger-ui/`
- ReDoc: `http://localhost:8000/api/schema/redoc/`
- OpenAPI schema: `http://localhost:8000/api/schema/`

Replace `http://localhost:8000` with the deployed server URL.

## HTTP conventions

- Paths are relative to the server root; application endpoints do not use an `/api/` prefix.
- JSON endpoints use `Content-Type: application/json`.
- Message and image-upload endpoints accept `multipart/form-data`.
- Most endpoints require JWT authentication:

  ```http
  Authorization: Bearer <access-token>
  ```

- Delete operations generally return `204 No Content`.
- Validation errors generally return `400`.
- Unauthenticated requests return `401`; permission failures return `403`; missing resources return `404`.
- Chat lists use page-number pagination with a default size of 20 and a maximum of 100.
- Message lists use cursor pagination with a default size of 30 and a maximum of 100.

## Authentication

### Obtain tokens

`POST /token/obtain/`

Request:

```json
{
  "username": "alice",
  "password": "your-password"
}
```

Success (`200 OK`):

```json
{
  "refresh": "<refresh-token>",
  "access": "<access-token>"
}
```

Access tokens expire after 30 minutes. Refresh tokens expire after one day.

### Refresh an access token

`POST /token/refresh/`

Request:

```json
{
  "refresh": "<refresh-token>"
}
```

Refresh-token rotation is enabled. Use the returned refresh token if one is returned.

### Verify a token

`POST /token/verify/`

Request:

```json
{
  "token": "<jwt>"
}
```

A valid token returns `200 OK` with an empty response body.

## Users

User creation is public. Other user endpoints require authentication.

### Create an account

`POST /users/create/`

Request:

```json
{
  "username": "alice",
  "password": "a-strong-password",
  "firstname": "Alice",
  "lastname": "Example",
  "bio": "Hello!"
}
```

`firstname`, `lastname`, and `bio` are optional.

Success (`201 Created`):

```json
{
  "id": 1,
  "username": "alice",
  "firstname": "Alice",
  "lastname": "Example",
  "bio": "Hello!",
  "profile_images": [],
  "date_created": "2026-01-01T12:00:00Z"
}
```

The password is write-only and is never returned.

### Get a user

`GET /users/{user_id}/`

Success (`200 OK`) returns the user representation shown above.

### Search users

`GET /users/search/?username={query}`

The `username` parameter is matched case-insensitively and may be partial. The authenticated user is excluded.

Success (`200 OK`) returns an array of user representations:

```json
[
  {
    "id": 2,
    "username": "alice2",
    "firstname": null,
    "lastname": null,
    "bio": null,
    "profile_images": [],
    "date_created": "2026-01-01T12:00:00Z"
  }
]
```

### Update the current user

`PATCH /users/update/`

Example request:

```json
{
  "bio": "Updated bio"
}
```

Permitted fields include `username`, `firstname`, `lastname`, and `bio`. Protected fields are ignored.

Success (`200 OK`) returns the updated user representation.

### Delete the current user

`DELETE /users/delete/`

Soft-deletes and deactivates the authenticated user.

Success: `204 No Content`.

### Add a profile image

`POST /users/add_profile/`

Request (`multipart/form-data`):

| Field | Type | Required |
| --- | --- | --- |
| `image` | Image file | Yes |

Success (`201 Created`):

```json
{
  "id": 10,
  "image": "/media/...",
  "date_created": "2026-01-01T12:00:00Z"
}
```

### Delete a profile image

`DELETE /users/delete_profile/?profile_id={profile_id}`

Success: `204 No Content`.

Missing `profile_id` returns `400`:

```json
{
  "detail": "profile_id is required."
}
```

## Chats

All chat endpoints require authentication. Chat types are `private`, `group`, and `channel`.

A chat response has this shape:

```json
{
  "id": 12,
  "type": "group",
  "name": "Project chat",
  "date_created": "2026-01-01T12:00:00Z",
  "date_updated": "2026-01-01T12:00:00Z",
  "bio": null,
  "is_public": false,
  "owner_id": 1,
  "members": [],
  "profile_images": [],
  "can_post": true,
  "is_admin": true
}
```

### List chats

`GET /chats/`

Returns active chats for the authenticated user.

Example page response:

```json
{
  "count": 42,
  "next": "http://localhost:8000/chats/?page=2",
  "previous": null,
  "results": []
}
```

Use `?page=2` or `?page_size=50` to control pagination.

### List public chats

`GET /chats/public/`

Returns public chats using the same page-number pagination format.

### Get a chat

`GET /chats/{chat_id}/`

Returns the chat representation.

### Create a group or channel

`POST /chats/create/`

Request:

```json
{
  "type": "group",
  "name": "Project chat",
  "bio": "A place to discuss the project",
  "is_public": false
}
```

The creator becomes the owner, active member, and owner-role admin.

Success (`201 Created`) returns the chat representation.

### Create or retrieve a private chat

`POST /chats/create-private/`

Request:

```json
{
  "user_id": 2
}
```

Returns `201 Created` for a new chat or `200 OK` for an existing private chat. You cannot create a private chat with yourself.

### Update a chat

`PATCH /chats/{chat_id}/update/`

Example request:

```json
{
  "name": "Renamed chat",
  "bio": "Updated description"
}
```

The `type` field cannot be changed through this endpoint.

Success (`200 OK`) returns the updated chat.

### Delete a chat

`DELETE /chats/{chat_id}/delete/`

Only the chat owner can delete it.

Success: `204 No Content`.

### Add a chat profile image

`POST /chats/{chat_id}/add-profile/`

Request (`multipart/form-data`):

| Field | Type | Required |
| --- | --- | --- |
| `image` | Image file | Yes |

Only the chat owner can change the profile image.

Success (`201 Created`):

```json
{
  "id": 4,
  "image": "/media/...",
  "date_created": "2026-01-01T12:00:00Z"
}
```

### Delete a chat profile image

`DELETE /chats/{chat_id}/delete-profile/`

Request:

```json
{
  "image_pk": 4
}
```

Success: `204 No Content`.

## Members and admins

### Join a public chat

`POST /members/create/`

Request:

```json
{
  "chat": 12
}
```

The authenticated user joins the chat. Private chats cannot gain members.

Success is `201 Created`, or `200 OK` if the user is already active.

### Add a member

`POST /members/add/`

Request:

```json
{
  "chat": 12,
  "user": 2
}
```

An admin must make this request to add another user.

Success (`201 Created`) or (`200 OK`) returns a member representation:

```json
{
  "id": 23,
  "user": {
    "id": 2,
    "username": "bob",
    "firstname": null,
    "lastname": null,
    "bio": null,
    "profile_images": [],
    "date_created": "2026-01-01T12:00:00Z"
  },
  "chat_id": 12,
  "user_id": 2,
  "joined_at": "2026-01-01T12:00:00Z",
  "left_at": null,
  "is_admin": false,
  "admin_role": null,
  "admin_id": null,
  "is_owner": null
}
```

### Leave or remove a member

`DELETE /members/{member_id}/delete/`

A member can leave their own membership. Removing another member requires chat-management permission. The owner cannot be removed.

Success: `204 No Content`.

### Promote a member to admin

`POST /admins/create/`

or:

`POST /admins/add/`

Request:

```json
{
  "member": 23
}
```

Only the chat owner can promote a member.

Success:

```json
{
  "id": 5,
  "member_id": 23,
  "member": {},
  "role": "admin",
  "date_created": "2026-01-01T12:00:00Z"
}
```

### Remove an admin

`DELETE /admins/{admin_id}/delete/`

Only the chat owner can remove an admin. The owner cannot be removed.

Success: `204 No Content`.

### Remove an admin by member

`POST /admins/remove/`

Request:

```json
{
  "member": 23
}
```

Success: `204 No Content`.

## Messages

Message creation and uploads use `multipart/form-data`. Message lists use cursor pagination with a default size of 30 and a maximum of 100.

A message response has this shape:

```json
{
  "id": 100,
  "chat_id": 12,
  "sender_id": 1,
  "sender_username": "alice",
  "text": "Hello!",
  "media_contents": [],
  "date_created": "2026-01-01T12:00:00Z",
  "is_seen": false,
  "is_edited": false,
  "reply_to": null
}
```

### List messages

`GET /chats/{chat_id}/messages/`

The authenticated user must be an active chat member.

Success:

```json
{
  "next": "http://localhost:8000/chats/12/messages/?cursor=...",
  "previous": null,
  "results": []
}
```

### Create a message

`POST /messages/create/`

Request (`multipart/form-data`):

| Field | Type | Required |
| --- | --- | --- |
| `chat_id` | Integer | Yes |
| `text` | String | No, unless media is provided |
| `images` | One or more image files | No |
| `videos` | One or more video files | No |
| `reply_to_id` | Integer or `null` | No |
| `scheduled_at` | ISO 8601 datetime or `null` | No |

Example text fields:

```text
chat_id=12
text=Hello!
```

Example reply fields:

```text
chat_id=12
text=Replying to you
reply_to_id=99
```

Scheduled times must be in the future. A message must contain non-empty text or at least one media file.

Success (`201 Created`) returns the message representation. Sent messages are broadcast to connected chat members.

### Edit a message

`PATCH /messages/{message_id}/update/`

Request:

```json
{
  "text": "Edited message"
}
```

Only the sender can edit a message. The text must not be blank.

Success (`200 OK`) returns the updated message representation.

### Delete a message

`DELETE /messages/{message_id}/delete/`

Only the sender can delete a message.

Success: `204 No Content`.

### Mark a message as seen

`POST /messages/{message_id}/mark-seen/`

No request body is required. The sender cannot mark their own message as seen.

Success (`200 OK`) returns the updated message representation.

### Delete message media

`DELETE /messages/media/{media_id}/`

Only the message sender can remove its media.

Success: `204 No Content`.

## Search messages

`GET /search/?q={query}`

Optional parameters:

| Parameter | Description |
| --- | --- |
| `q` | Search text. Empty queries return no results. |
| `chat_id` | Restrict results to one accessible chat. |

Success (`200 OK`):

```json
{
  "results": []
}
```

Search is powered by Elasticsearch and restricted to the authenticated user's active chats.

## WebSockets

Use `ws://` locally and `wss://` in production. Pass a JWT access token in the `token` query parameter.

### Chat connection

```text
ws://localhost:8000/ws/chat/{chat_id}/?token=<access-token>
```

The authenticated user must be an active member.

Initial presence event:

```json
{
  "type": "presence",
  "chat_id": 12,
  "online_count": 2,
  "online_user_ids": [1, 2]
}
```

Other chat events include:

```json
{
  "type": "message_updated",
  "data": {}
}
```

```json
{
  "type": "message_deleted",
  "message_id": 100
}
```

```json
{
  "type": "message.seen",
  "message_ids": [100],
  "user_id": 2
}
```

Unauthorized connections are closed with `4401`. Active-membership failures are closed with `4403`.

### User notification connection

```text
ws://localhost:8000/ws/user/?token=<access-token>
```

Example chat-list event:

```json
{
  "type": "chat_list_update",
  "event": "chat_created",
  "chat_id": 12,
  "chat_type": "group"
}
```

## Frontend integration

1. Create a user with `POST /users/create/`.
2. Obtain JWT tokens with `POST /token/obtain/`.
3. Send the access token using `Authorization: Bearer <token>`.
4. Fetch chats and messages with the REST endpoints.
5. Connect to the chat WebSocket for message and presence updates.
6. Connect to the user WebSocket for chat-list notifications.
7. Refresh expired access tokens using `/token/refresh/`.

Configure `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to include the frontend origin.

## Testing

```bash
pytest
```

Tests use pytest and pytest-django. Media is written to temporary directories and Celery scheduled tasks are mocked.

## Security

- Never commit `.env` or secrets.
- Use a strong Django `SECRET_KEY` and database password in production.
- Restrict `ALLOWED_HOSTS`, CORS origins, trusted origins, and WebSocket origins.
- Serve the application over HTTPS and use `wss://` WebSocket URLs.
- Apply a suitable retention policy to chat, profile, and message media data.

## License

This project is licensed under the [MIT License](LICENSE).