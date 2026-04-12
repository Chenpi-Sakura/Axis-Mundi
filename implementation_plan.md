# Implementation Plan

[Overview]
为 AI 对话面板添加左下角大小调节功能，用户可以通过拖拽左下角同时调整面板的宽度和高度，同时保持面板的右边缘和上边缘位置固定。

在现有代码基础上，仅修改 `src/components/ai/GlobalAiPanel.vue` 文件，添加一个新的拖拽调整器（右下角区域），实现对角线固定（右下/左上）的缩放交互体验。

[Types]
无新增类型定义，仅修改现有响应式变量：

**现有变量（需扩展功能）：**
- `panelWidth` (ref<number>): 面板宽度，初始值 360px
- `panelHeight` (ref<number>): 面板高度，初始值 720px  
- `panelRight` (ref<number>): 面板距右侧距离，初始值 24px
- `panelTop` (ref<number>): 面板距顶部距离，初始值 78px
- `resizeMode` (ref<string>): 当前调整模式，值可为 'height' | 'width-left' | **'corner'**
- `initialRight` (ref<number>): 拖拽开始时的右侧距离
- `initialTop` (ref<number>): 拖拽开始时的顶部距离

[Files]
Single sentence describing file modifications.

**仅修改单个文件：**
- `src/components/ai/GlobalAiPanel.vue` - 添加左下角角落调整器

详细变更：
1. **模板部分（第7-67行）**：
   - 添加新的角落拖拽调整器 `<div class="resize-handle resize-corner" @mousedown.stop="startResizeCorner($event)"></div>`
   - 位置：左下角区域

2. **脚本部分（第71-320行）**：
   - 在 `startResizeCorner` 函数中添加角落调整逻辑
   - 在 `handleMouseMove` 函数中添加 `corner` 模式处理
   - 调整逻辑：拖拽时改变 `panelWidth` 和 `panelHeight`，同时调整 `panelRight` 和 `panelTop` 以保持右下角位置不变

3. **样式部分（第322-827行）**：
   - 添加 `.resize-corner` 样式，定义左下角调整手柄的视觉外观

[Functions]
Single sentence describing function modifications.

**修改现有函数：**

1. `startResizeWidth(event)` (第266-272行)
   - 文件：`src/components/ai/GlobalAiPanel.vue`
   - 变更：无结构变更，仅扩展 `resizeMode` 选项支持 'corner'

2. `startResizeHeight(event)` (第257-263行)
   - 文件：`src/components/ai/GlobalAiPanel.vue`
   - 变更：无结构变更，仅扩展 `resizeMode` 选项支持 'corner'

3. `startResizeCorner(event)` **（新增）**
   - 文件：`src/components/ai/GlobalAiPanel.vue`
   - 用途：初始化角落拖拽调整
   - 签名：`function startResizeCorner(event: MouseEvent): void`
   - 逻辑：
     - 设置 `isResizing.value = true`
     - 设置 `resizeMode.value = 'corner'`
     - 记录初始鼠标位置 `initialMouseX`, `initialMouseY`
     - 记录初始尺寸 `initialWidth`, `initialHeight`
     - 记录初始位置 `initialRight`, `initialTop`（关键：保持右下角固定）

4. `handleMouseMove(event)` (第274-304行)
   - 文件：`src/components/ai/GlobalAiPanel.vue`
   - 变更：添加 `corner` 模式的处理分支
   - 逻辑：
     ```javascript
     if (resizeMode.value === 'corner') {
       const deltaX = event.clientX - initialMouseX.value
       const deltaY = event.clientY - initialMouseY.value
       // 新宽度 = 初始宽度 + deltaX
       // 新高度 = 初始高度 + deltaY
       // 右下角保持固定：panelRight 不变，panelTop 不变
       // 边界检测：minWidth/maxWidth, minHeight/maxHeight
     }
     ```

5. `stopInteraction()` (第306-319行)
   - 文件：`src/components/ai/GlobalAiPanel.vue`
   - 变更：无需修改，已自动处理所有 resizeMode

[Classes]
Single sentence describing class modifications.

无新增或修改类。此组件使用 Vue 3 Composition API (`<script setup>`)，无类定义。

[Dependencies]
Single sentence describing dependency modifications.

无新增依赖。此功能使用原生 JavaScript 事件系统实现拖拽，无需外部库。

[Testing]
Single sentence describing testing approach.

**测试验证点：**

1. **角落拖拽功能测试**：
   - 拖拽左下角调整手柄，面板应同时改变宽度和高度
   - 右边缘和上边缘位置应保持不变
   - 面板右下角应跟随鼠标移动

2. **边界条件测试**：
   - 拖拽至最小尺寸限制（300x400px）时停止
   - 拖拽至最大尺寸限制（700x850px）时停止
   - 窗口缩小时面板自动调整（已有逻辑）

3. **现有功能回归测试**：
   - 验证现有的右侧宽度调整仍然正常
   - 验证现有的底部高度调整仍然正常
   - 验证面板拖拽移动功能仍然正常
   - 验证 localStorage 持久化仍然正常

4. **视觉一致性测试**：
   - 角落调整手柄样式与现有调整器视觉一致
   - hover 状态动画效果正常

[Implementation Order]
Single sentence describing the implementation sequence.

1. 在模板中添加左下角角落调整器 DOM 元素
2. 添加 `startResizeCorner` 函数初始化角落拖拽
3. 在 `handleMouseMove` 中添加 corner 模式的尺寸计算逻辑
4. 添加 `.resize-corner` CSS 样式
5. 验证所有功能正常工作
