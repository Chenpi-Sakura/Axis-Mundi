# API 接口文档

本文档详细说明天枢地轴平台的 REST API 接口。

---

## 目录

1. [决策引擎 API](#一决策引擎-api)
2. [法律法规数据库 API](#二法律法规数据库-api)

---

## 一、决策引擎 API

### 1. 健康检查

**接口**：`GET /health`

**说明**：检查服务是否正常运行

**响应示例**：
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00"
}
```

---

### 2. 启动决策流程

**接口**：`POST /api/decision/start`

**说明**：启动一个新的多智能体协作决策流程

**请求体**：
```json
{
  "scenario": "无人机需要在15分钟内将急救药品送达事故现场",
  "context_data": {
    "uav_data": "...",
    "accident_data": "...",
    "noflyzone_data": "..."
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| scenario | string | 是 | 决策场景描述 |
| context_data | object | 否 | 上下文数据 |

**响应示例**：
```json
{
  "decision_id": "dec_a1b2c3d4e5f6",
  "status": "queued",
  "message": "决策流程已启动"
}
```

---

### 3. 获取决策结果

**接口**：`GET /api/decision/{decision_id}`

**说明**：获取指定决策的结果

**路径参数**：
- `decision_id`：决策唯一标识

**响应示例**：
```json
{
  "decision_id": "dec_a1b2c3d4e5f6",
  "scenario": "无人机需要在15分钟内将急救药品送达事故现场",
  "status": "completed",
  "top_plans": [
    {
      "agent": "Safety",
      "plan": "优先选择绕过禁飞区的航线...",
      "scores": {
        "efficiency": 0.85,
        "safety": 0.95,
        "cost": 0.70,
        "compliance": 0.90
      },
      "total_score": 0.88
    }
  ],
  "created_at": "2024-01-15T10:30:00"
}
```

---

### 4. 订阅决策进度（SSE）

**接口**：`GET /api/decision/{decision_id}/stream`

**说明**：通过 Server-Sent Events 实时接收决策进度

**路径参数**：
- `decision_id`：决策唯一标识

**SSE 事件类型**：

| 事件 | 说明 | 数据示例 |
|------|------|----------|
| `connected` | 连接成功 | `{"decision_id": "dec_xxx", "status": "running"}` |
| `phase` | 阶段切换 | `{"phase": "initial", "message": "生成初始方案..."}` |
| `agent_initial` | 智能体生成初始方案 | `{"agent": "Safety", "plan": "..."}` |
| `debate_start` | 开始辩论 | `{"agent": "Safety", "message": "审阅其他方案..."}` |
| `agent_revised` | 智能体修订方案 | `{"agent": "Safety", "plan": "..."}` |
| `completed` | 决策完成 | `{"top_plans": [...], "full_ranking": [...]}` |
| `error` | 发生错误 | `{"message": "错误描述"}` |
| `heartbeat` | 心跳保活 | `{"timestamp": "..."}` |

---

### 5. 重新运行决策

**接口**：`POST /api/decision/{decision_id}/rerun`

**说明**：基于历史决策重新运行

**路径参数**：
- `decision_id`：决策唯一标识

**响应示例**：
```json
{
  "decision_id": "dec_new123",
  "status": "queued",
  "message": "决策流程已重新启动"
}
```

---

### 6. 删除决策记录

**接口**：`DELETE /api/decision/{decision_id}`

**说明**：删除指定的决策记录

**路径参数**：
- `decision_id`：决策唯一标识

**响应示例**：
```json
{
  "message": "决策记录已删除"
}
```

---

### 7. 获取决策历史

**接口**：`GET /api/decision/history`

**说明**：获取所有历史决策记录

**查询参数**：
- `limit`：返回数量（默认 20）
- `offset`：偏移量（默认 0）

**响应示例**：
```json
{
  "items": [
    {
      "decision_id": "dec_a1b2c3d4e5f6",
      "scenario": "...",
      "status": "completed",
      "created_at": "2024-01-15T10:30:00"
    }
  ],
  "total": 15,
  "limit": 20,
  "offset": 0
}
```

---

## 二、法律法规数据库 API

### 1. 搜索法规列表

**接口**：`GET /api/laws/regulations`

**说明**：搜索法规文件列表，支持关键词和模糊搜索

**查询参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 否 | 搜索关键词 |
| category | string | 否 | 法规分类 |
| fuzzy | boolean | 否 | 是否模糊搜索（默认 false） |
| limit | integer | 否 | 每页数量（默认 20） |
| offset | integer | 否 | 偏移量（默认 0） |

**模糊搜索说明**：
- `fuzzy=false`：仅搜索标题和关键词
- `fuzzy=true`：搜索标题、关键词和正文内容

**响应示例**：
```json
{
  "items": [
    {
      "id": 1,
      "title": "中华人民共和国反电信网络诈骗法",
      "category": "国家法律",
      "issuing_authority": "全国人大常委会",
      "issue_date": "2022-09-02",
      "effective_date": "2022-12-01",
      "summary": "为了预防、遏制和打击电信网络诈骗活动...",
      "keywords": "电信诈骗,网络诈骗,反诈",
      "doc_number": "中华人民共和国主席令第一一九号",
      "created_at": "2024-01-15T10:30:00"
    }
  ],
  "total": 25,
  "limit": 20,
  "offset": 0
}
```

---

### 2. 获取法规详情

**接口**：`GET /api/laws/regulations/{reg_id}`

**说明**：根据ID获取法规详细信息，包括正文内容

**路径参数**：
- `reg_id`：法规ID

**响应示例**：
```json
{
  "id": 1,
  "title": "中华人民共和国反电信网络诈骗法",
  "category": "国家法律",
  "issuing_authority": "全国人大常委会",
  "issue_date": "2022-09-02",
  "effective_date": "2022-12-01",
  "summary": "为了预防、遏制和打击电信网络诈骗活动...",
  "keywords": "电信诈骗,网络诈骗,反诈",
  "doc_number": "中华人民共和国主席令第一一九号",
  "content": "全文共50条，涵盖电信治理、金融治理、互联网治理等方面。",
  "created_at": "2024-01-15T10:30:00"
}
```

---

### 3. 搜索SOP列表

**接口**：`GET /api/laws/sops`

**说明**：搜索标准操作程序（SOP）列表

**查询参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 否 | 搜索关键词 |
| category | string | 否 | SOP分类 |
| department | string | 否 | 所属部门 |
| fuzzy | boolean | 否 | 是否模糊搜索（默认 false） |
| limit | integer | 否 | 每页数量（默认 20） |
| offset | integer | 否 | 偏移量（默认 0） |

**响应示例**：
```json
{
  "items": [
    {
      "id": 1,
      "title": "无人机飞行前检查流程",
      "category": "飞行安全",
      "department": "飞行运营部",
      "version": "V2.1",
      "summary": "标准化的无人机飞行前检查流程，确保飞行安全。",
      "keywords": "无人机,飞行前,检查,安全",
      "created_at": "2024-01-15T10:30:00",
      "updated_at": "2024-01-15T10:30:00"
    }
  ],
  "total": 10,
  "limit": 20,
  "offset": 0
}
```

---

### 4. 获取SOP详情

**接口**：`GET /api/laws/sops/{sop_id}`

**说明**：根据ID获取SOP详细信息，包括正文内容

**路径参数**：
- `sop_id`：SOP ID

**响应示例**：
```json
{
  "id": 1,
  "title": "无人机飞行前检查流程",
  "category": "飞行安全",
  "department": "飞行运营部",
  "version": "V2.1",
  "summary": "标准化的无人机飞行前检查流程，确保飞行安全。",
  "keywords": "无人机,飞行前,检查,安全",
  "content": "1. 外观检查\n2. 电池检查\n3. 螺旋桨检查\n4. 遥控器检查\n5. GPS信号检查\n6. 返航设置检查",
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:30:00"
}
```

---

### 5. 获取所有分类

**接口**：`GET /api/laws/categories`

**说明**：获取所有法规分类、SOP分类和部门列表

**响应示例**：
```json
{
  "regulation_categories": [
    "国家法律",
    "行政法规",
    "部门规章",
    "地方性法规"
  ],
  "sop_categories": [
    "飞行安全",
    "应急响应",
    "空域管理",
    "设备维护"
  ],
  "departments": [
    "飞行运营部",
    "安全监察部",
    "空域协调部",
    "技术保障部"
  ]
}
```

---

## 错误响应

所有接口在发生错误时返回统一的错误响应格式：

```json
{
  "detail": "错误描述"
}
```

常见错误状态码：

| 状态码 | 说明 |
|--------|------|
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

---

## 使用示例

### cURL

```bash
# 健康检查
curl http://localhost:8000/health

# 搜索法规
curl "http://localhost:8000/api/laws/regulations?keyword=电信诈骗&fuzzy=true"

# 获取法规详情
curl http://localhost:8000/api/laws/regulations/1

# 启动决策
curl -X POST http://localhost:8000/api/decision/start \
  -H "Content-Type: application/json" \
  -d '{"scenario": "无人机需要在15分钟内将急救药品送达事故现场"}'
```

### JavaScript

```javascript
// 获取法规列表
const response = await fetch('http://localhost:8000/api/laws/regulations?keyword=电信诈骗&fuzzy=true')
const data = await response.json()
console.log(data.items)

// 获取决策结果
const decision = await fetch('http://localhost:8000/api/decision/dec_xxx')
const result = await decision.json()
console.log(result.top_plans)
```
