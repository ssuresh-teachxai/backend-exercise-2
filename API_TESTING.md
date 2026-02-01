# API Testing Guide - cURL Commands

This document contains cURL commands to test all the Document Management System APIs.

## Base URL

```
http://localhost:8000
```

---

## 1. Authentication APIs

### Register a New User

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "mypassword123"
  }'
```

**Expected Response (201):**
```json
{
  "id": 1,
  "email": "user@example.com"
}
```

### Login and Get JWT Token

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "mypassword123"
  }'
```

**Expected Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

> **Note:** Save the `access_token` value for use in subsequent requests.

---

## 2. Folder APIs (Protected - Requires JWT)

Set your token as an environment variable for convenience:

```bash
export TOKEN="your_jwt_token_here"
```

### Create a New Folder (Root Level)

```bash
curl -X POST http://localhost:8000/folders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "My Documents",
    "parent_folder_id": null
  }'
```

**Expected Response (201):**
```json
{
  "id": 1,
  "name": "My Documents",
  "parent_folder_id": null,
  "created_at": "2026-02-01 12:00:00",
  "updated_at": "2026-02-01 12:00:00"
}
```

### Create a Subfolder (Nested Folder)

```bash
curl -X POST http://localhost:8000/folders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Work Files",
    "parent_folder_id": 1
  }'
```

**Expected Response (201):**
```json
{
  "id": 2,
  "name": "Work Files",
  "parent_folder_id": 1,
  "created_at": "2026-02-01 12:01:00",
  "updated_at": "2026-02-01 12:01:00"
}
```

### Get Folder Metadata and Contents

```bash
curl -X GET http://localhost:8000/folders/1 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response (200):**
```json
{
  "id": 1,
  "name": "My Documents",
  "parent_folder_id": null,
  "created_at": "2026-02-01 12:00:00",
  "updated_at": "2026-02-01 12:00:00",
  "subfolders": [
    {
      "id": 2,
      "name": "Work Files",
      "parent_folder_id": 1,
      "created_at": "2026-02-01 12:01:00",
      "updated_at": "2026-02-01 12:01:00"
    }
  ],
  "files": []
}
```

### Rename a Folder

```bash
curl -X PATCH http://localhost:8000/folders/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "My Renamed Documents"
  }'
```

**Expected Response (200):**
```json
{
  "id": 1,
  "name": "My Renamed Documents",
  "parent_folder_id": null,
  "created_at": "2026-02-01 12:00:00",
  "updated_at": "2026-02-01 12:05:00"
}
```

### Delete a Folder

```bash
curl -X DELETE http://localhost:8000/folders/2 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response (204):** No content

---

## 3. File APIs (Protected - Requires JWT)

### Upload a File (Base64 Encoded)

First, encode your file content to base64. Example for "Hello World!":

```bash
echo -n "Hello World!" | base64
# Output: SGVsbG8gV29ybGQh
```

Then upload:

```bash
curl -X POST http://localhost:8000/files \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "hello.txt",
    "content": "SGVsbG8gV29ybGQh",
    "parent_folder_id": 1
  }'
```

**Expected Response (201):**
```json
{
  "id": 1,
  "name": "hello.txt",
  "size": 12,
  "mime_type": "text/plain",
  "parent_folder_id": 1,
  "created_at": "2026-02-01 12:10:00",
  "updated_at": "2026-02-01 12:10:00"
}
```

### Upload a File to Root Level

```bash
curl -X POST http://localhost:8000/files \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "notes.txt",
    "content": "VGhpcyBpcyBhIG5vdGU=",
    "parent_folder_id": null
  }'
```

### Get File Metadata

```bash
curl -X GET http://localhost:8000/files/1 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response (200):**
```json
{
  "id": 1,
  "name": "hello.txt",
  "size": 12,
  "mime_type": "text/plain",
  "parent_folder_id": 1,
  "created_at": "2026-02-01 12:10:00",
  "updated_at": "2026-02-01 12:10:00"
}
```

### Download File Content

```bash
curl -X GET http://localhost:8000/files/1/download \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response (200):**
```json
{
  "name": "hello.txt",
  "content": "SGVsbG8gV29ybGQh",
  "mime_type": "text/plain"
}
```

To decode the content:

```bash
echo "SGVsbG8gV29ybGQh" | base64 -d
# Output: Hello World!
```

### Rename a File

```bash
curl -X PATCH http://localhost:8000/files/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "greeting.txt"
  }'
```

**Expected Response (200):**
```json
{
  "id": 1,
  "name": "greeting.txt",
  "size": 12,
  "mime_type": "text/plain",
  "parent_folder_id": 1,
  "created_at": "2026-02-01 12:10:00",
  "updated_at": "2026-02-01 12:15:00"
}
```

### Move a File to Different Folder

```bash
curl -X PATCH http://localhost:8000/files/1/move \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "parent_folder_id": 2
  }'
```

**Expected Response (200):**
```json
{
  "id": 1,
  "name": "greeting.txt",
  "size": 12,
  "mime_type": "text/plain",
  "parent_folder_id": 2,
  "created_at": "2026-02-01 12:10:00",
  "updated_at": "2026-02-01 12:20:00"
}
```

### Move a File to Root Level

```bash
curl -X PATCH http://localhost:8000/files/1/move \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "parent_folder_id": null
  }'
```

### Delete a File

```bash
curl -X DELETE http://localhost:8000/files/1 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response (204):** No content

---

## 4. Health Check

```bash
curl -X GET http://localhost:8000/health
```

**Expected Response (200):**
```json
{
  "status": "healthy"
}
```

---

## Quick Test Script

Run all tests in sequence:

```bash
#!/bin/bash

BASE_URL="http://localhost:8000"

echo "=== 1. Register User ==="
curl -s -X POST $BASE_URL/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123"}'
echo -e "\n"

echo "=== 2. Login ==="
RESPONSE=$(curl -s -X POST $BASE_URL/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123"}')
echo $RESPONSE
TOKEN=$(echo $RESPONSE | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
echo -e "\n"

echo "=== 3. Create Folder ==="
curl -s -X POST $BASE_URL/folders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"Test Folder","parent_folder_id":null}'
echo -e "\n"

echo "=== 4. Upload File ==="
curl -s -X POST $BASE_URL/files \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"test.txt","content":"SGVsbG8gV29ybGQh","parent_folder_id":1}'
echo -e "\n"

echo "=== 5. Get Folder Contents ==="
curl -s -X GET $BASE_URL/folders/1 \
  -H "Authorization: Bearer $TOKEN"
echo -e "\n"

echo "=== 6. Download File ==="
curl -s -X GET $BASE_URL/files/1/download \
  -H "Authorization: Bearer $TOKEN"
echo -e "\n"

echo "=== Done ==="
```

---

## Error Responses

### 401 Unauthorized (Missing/Invalid Token)
```json
{
  "detail": "Could not validate credentials"
}
```

### 404 Not Found
```json
{
  "detail": "Folder not found"
}
```

### 400 Bad Request (Email Already Registered)
```json
{
  "detail": "Email already registered"
}
```

### 400 Bad Request (Invalid Base64)
```json
{
  "detail": "Invalid base64 content"
}
```
