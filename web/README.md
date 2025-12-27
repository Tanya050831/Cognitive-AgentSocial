# 圆桌对话系统前端

这是圆桌对话系统的前端部分，提供了一个直观的可视化界面，用于展示多智能体之间的对话和情绪变化。

## 功能特点

- 圆桌式布局，直观展示5个智能体的交互
- 实时情绪指示器，显示每个智能体的情绪状态
- 对话气泡效果，清晰展示当前说话的智能体
- 对话历史记录，支持滚动查看和清空
- 控制面板，可以启动/停止对话，刷新数据
- 智能体列表，显示所有智能体的状态
- 统计信息，展示总轮次和活跃智能体数量
- 响应式设计，适配不同屏幕尺寸

## 文件结构

```
web/
├── index.html         # 主界面HTML
├── style.css          # 样式表
├── script.js          # 主要JavaScript代码
├── demo.html          # 演示模式HTML
├── README.md          # 说明文档
├── start.bat          # Windows启动脚本
└── avatars/           # 智能体头像目录
    ├── zhang.png      # 张伟头像
    ├── li.png         # 李娜头像
    ├── wang.png       # 王强头像
    ├── chen.png       # 陈思头像
    └── zhao.png       # 赵阳头像
```

## 安装与使用

### 方法一：使用启动脚本

1. 确保后端API服务已启动（默认端口8000）
2. 双击运行`start.bat`脚本
3. 浏览器将自动打开前端界面

### 方法二：手动打开

1. 确保后端API服务已启动（默认端口8000）
2. 在浏览器中打开`index.html`文件
3. 点击"开始对话"按钮开始交互

### 演示模式

如果想在没有后端的情况下测试前端功能，可以使用演示模式：

1. 在浏览器中打开`demo.html`文件
2. 使用演示控制面板测试各项功能

## API接口

前端通过以下API与后端通信：

- **获取最新会话ID**: `GET http://localhost:8000/api/latest-session`
- **获取对话历史**: `GET http://localhost:8000/api/session/{sessionId}/conversation`
- **获取智能体状态**: `GET http://localhost:8000/api/session/{sessionId}/agents`

## 配置

默认API地址为`http://localhost:8000/api`，如需修改，请在`script.js`文件中更新`API_BASE_URL`变量：

```javascript
const API_BASE_URL = "http://localhost:8000/api"; // 修改为你的API地址
```

## 浏览器兼容性

- Chrome 60+
- Firefox 55+
- Edge 79+
- Safari 12+

## 技术栈

- HTML5
- CSS3 (Flexbox, Grid, CSS Variables, Animations)
- JavaScript (ES6+)

## 开发者

如需修改或扩展前端功能，请参考以下文件：

- `script.js`: 包含所有交互逻辑和API调用
- `style.css`: 包含所有样式定义
- `index.html`: 主界面结构

## 故障排除

1. **无法连接到API**
   - 确认后端服务已启动
   - 检查API端口是否正确
   - 检查浏览器控制台是否有CORS错误

2. **界面显示异常**
   - 尝试清除浏览器缓存
   - 确保使用最新版本的浏览器
   - 检查是否有JavaScript错误

3. **头像无法显示**
   - 确认`avatars`文件夹中的图片文件存在
   - 检查图片文件名是否正确

## 更新日志

### 版本 1.0.0
- 初始版本发布
- 实现基本的圆桌对话界面
- 支持实时情绪显示
- 添加对话历史功能
- 集成后端API 