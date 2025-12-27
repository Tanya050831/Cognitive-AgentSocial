// 全局变量
let currentSessionId = null;
let isRunning = false;
let updateInterval = null;
let lastTurnCount = 0;
let failedAttempts = 0; // 添加失败计数
const API_BASE_URL = "http://localhost:8000/api"; // API基础URL

// 智能体信息映射
const agentInfo = {
    '001': { name: '张伟', avatar: 'zhang.png' },
    '002': { name: '李娜', avatar: 'li.png' },
    '003': { name: '王强', avatar: 'wang.png' },
    '004': { name: '陈思', avatar: 'chen.png' },
    '005': { name: '赵阳', avatar: 'zhao.png' }
};

// DOM元素
const elements = {
    sessionId: document.getElementById('session-id'),
    turnCount: document.getElementById('turn-count'),
    startBtn: document.getElementById('start-btn'),
    stopBtn: document.getElementById('stop-btn'),
    refreshBtn: document.getElementById('refresh-btn'),
    agentList: document.getElementById('agent-list'),
    stats: document.getElementById('stats'),
    totalTurns: document.getElementById('total-turns'),
    activeAgents: document.getElementById('active-agents'),
    historyContent: document.getElementById('history-content'),
    clearHistory: document.getElementById('clear-history')
};

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    initializeInterface();
    bindEvents();
    loadLatestSession();
    setupReconnection();
});

// 绑定事件
function bindEvents() {
    elements.startBtn.addEventListener('click', startConversation);
    elements.stopBtn.addEventListener('click', stopConversation);
    elements.refreshBtn.addEventListener('click', refreshData);
    elements.clearHistory.addEventListener('click', clearHistory);
}

// 初始化界面
function initializeInterface() {
    // 初始化角色列表
    initializeAgentList();
    
    // 显示占位符头像
    document.querySelectorAll('.avatar-placeholder').forEach(placeholder => {
        placeholder.style.display = 'flex';
    });
    
    // 添加API状态指示器
    const statusBar = document.querySelector('.status-bar');
    const apiStatus = document.createElement('div');
    apiStatus.className = 'api-status';
    apiStatus.innerHTML = '<span class="status-dot"></span> <span class="status-text">检查API连接...</span>';
    statusBar.appendChild(apiStatus);
    
    // 检查API连接
    checkApiConnection();
}

// 初始化角色列表
function initializeAgentList() {
    elements.agentList.innerHTML = '';
    
    Object.entries(agentInfo).forEach(([id, info]) => {
        const agentItem = document.createElement('div');
        agentItem.className = 'agent-item';
        agentItem.id = `agent-item-${id}`;
        
        agentItem.innerHTML = `
            <div class="agent-mini-avatar" style="width: 30px; height: 30px; border-radius: 50%; background: linear-gradient(135deg, #3498db, #2ecc71); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; font-size: 14px;">
                ${info.name.charAt(0)}
            </div>
            <div>
                <div style="font-weight: bold;">${info.name}</div>
                <div style="font-size: 12px; color: #666;">情绪: <span class="emotion-text">中性</span></div>
            </div>
        `;
        
        elements.agentList.appendChild(agentItem);
    });
}

// 开始对话
async function startConversation() {
    try {
        elements.startBtn.disabled = true;
        elements.startBtn.textContent = '启动中...';
        
        // 调用后端API启动对话
        // 注意：在实际集成中，这里应该调用后端API来启动对话
        // 目前我们只是模拟这个过程
        await simulateStart();
        
        isRunning = true;
        elements.startBtn.disabled = true;
        elements.stopBtn.disabled = false;
        elements.startBtn.textContent = '对话进行中';
        
        // 开始定期更新数据
        startDataUpdate();
        
        showMessage('对话已开始！', 'success');
        
    } catch (error) {
        console.error('启动对话失败:', error);
        showMessage('启动失败: ' + error.message, 'error');
        
        elements.startBtn.disabled = false;
        elements.startBtn.textContent = '开始对话';
    }
}

// 停止对话
async function stopConversation() {
    try {
        elements.stopBtn.disabled = true;
        elements.stopBtn.textContent = '停止中...';
        
        // 停止数据更新
        stopDataUpdate();
        
        isRunning = false;
        elements.startBtn.disabled = false;
        elements.stopBtn.disabled = true;
        elements.startBtn.textContent = '开始对话';
        elements.stopBtn.textContent = '停止对话';
        
        showMessage('对话已停止', 'info');
        
    } catch (error) {
        console.error('停止对话失败:', error);
        showMessage('停止失败: ' + error.message, 'error');
    }
}

// 刷新数据
async function refreshData() {
    try {
        elements.refreshBtn.disabled = true;
        elements.refreshBtn.textContent = '刷新中...';
        
        await loadLatestSession();
        
        elements.refreshBtn.disabled = false;
        elements.refreshBtn.textContent = '刷新数据';
        
        showMessage('数据已刷新', 'success');
        
    } catch (error) {
        console.error('刷新数据失败:', error);
        showMessage('刷新失败: ' + error.message, 'error');
        
        elements.refreshBtn.disabled = false;
        elements.refreshBtn.textContent = '刷新数据';
    }
}

// 加载最新会话
async function loadLatestSession() {
    try {
        // 获取最新会话ID
        const sessionId = await getLatestSessionId();
        if (sessionId) {
            currentSessionId = sessionId;
            elements.sessionId.textContent = `会话ID: ${sessionId}`;
            
            // 加载会话数据
            await loadSessionData(sessionId);
        } else {
            elements.sessionId.textContent = '会话ID: 未找到';
            showMessage('未找到活动会话', 'warning');
        }
    } catch (error) {
        console.error('加载会话失败:', error);
        elements.sessionId.textContent = '会话ID: 加载失败';
        showMessage('加载会话失败', 'error');
    }
}

// 获取最新会话ID
async function getLatestSessionId() {
    try {
        // 调用API获取最新会话ID
        const response = await fetch(`${API_BASE_URL}/latest-session`);
        
        if (!response.ok) {
            throw new Error(`API请求失败: ${response.status} ${response.statusText}`);
        }
        
        const data = await response.json();
        
        if (data.status === 'error') {
            throw new Error(data.message);
        }
        
        return data.sessionId;
    } catch (error) {
        console.error('获取会话ID失败:', error);
        throw error;
    }
}

// 加载会话数据
async function loadSessionData(sessionId) {
    try {
        failedAttempts = 0; // 重置失败计数
        
        // 并行加载对话历史和智能体状态
        const [conversationData, agentsData] = await Promise.all([
            loadConversationHistory(sessionId),
            loadAgentStates(sessionId)
        ]);
        
        // 更新界面
        updateConversationDisplay(conversationData);
        updateAgentStates(agentsData);
        
        // 显示API连接正常的消息（仅在之前失败后）
        if (document.querySelector('.message-error')) {
            showMessage('API连接已恢复', 'success');
        }
        
    } catch (error) {
        console.error('加载会话数据失败:', error);
        showMessage('无法连接到API，请检查后端服务是否运行', 'error');
        throw error;
    }
}

// 加载对话历史
async function loadConversationHistory(sessionId) {
    try {
        const response = await fetch(`${API_BASE_URL}/session/${sessionId}/conversation`);
        
        if (!response.ok) {
            throw new Error(`API请求失败: ${response.status} ${response.statusText}`);
        }
        
        const data = await response.json();
        
        // 如果后端数据中没有时间戳，为每条消息添加时间戳
        // 这里我们使用本地存储的时间戳或生成新的时间戳
        if (data.turns && Array.isArray(data.turns)) {
            // 获取之前保存的时间戳（如果有）
            const savedTimestamps = JSON.parse(localStorage.getItem(`timestamps_${sessionId}`) || '{}');
            
            // 为每条没有时间戳的消息添加时间戳
            data.turns.forEach((turn, index) => {
                const turnId = `${turn.speaker_name}_${index}`;
                
                // 如果消息没有时间戳
                if (!turn.timestamp) {
                    // 使用保存的时间戳或生成新的时间戳
                    if (savedTimestamps[turnId]) {
                        turn.timestamp = savedTimestamps[turnId];
                    } else {
                        // 为历史消息生成一个合理的时间戳
                        // 假设消息是按时间顺序排列的，每条消息间隔30秒
                        const baseTime = new Date();
                        baseTime.setSeconds(baseTime.getSeconds() - (data.turns.length - index) * 30);
                        turn.timestamp = baseTime.toISOString();
                        
                        // 保存时间戳
                        savedTimestamps[turnId] = turn.timestamp;
                    }
                }
            });
            
            // 保存时间戳到本地存储
            localStorage.setItem(`timestamps_${sessionId}`, JSON.stringify(savedTimestamps));
        }
        
        return data;
    } catch (error) {
        console.error('加载对话历史失败:', error);
        throw error;
    }
}

// 加载智能体状态
async function loadAgentStates(sessionId) {
    try {
        const response = await fetch(`${API_BASE_URL}/session/${sessionId}/agents`);
        
        if (!response.ok) {
            throw new Error(`API请求失败: ${response.status} ${response.statusText}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('加载智能体状态失败:', error);
        throw error;
    }
}

// 更新对话显示
function updateConversationDisplay(data) {
    // 更新轮次计数
    elements.turnCount.textContent = `轮次: ${data.current_turn}`;
    elements.totalTurns.textContent = data.current_turn;
    
    // 检查是否有新对话
    const newTurns = data.current_turn - lastTurnCount;
    lastTurnCount = data.current_turn;
    
    // 更新历史记录
    updateHistoryPanel(data.turns);
    
    // 如果有新对话，显示在圆桌上
    if (newTurns > 0 && data.turns.length > 0) {
        // 获取最新的n条消息
        const latestTurns = data.turns.slice(-newTurns);
        
        // 清除所有现有气泡，确保只显示最新消息
        document.querySelectorAll('.agent').forEach(agent => {
            agent.classList.remove('speaking');
            const bubble = agent.querySelector('.speech-bubble');
            if (bubble) {
                bubble.style.display = 'none';
            }
        });
        
        // 只显示最新一条消息的气泡
        const latestTurn = latestTurns[latestTurns.length - 1];
        showSpeechBubble(latestTurn.speaker_name, latestTurn.message);
    }
}

// 更新智能体状态
function updateAgentStates(states) {
    let activeCount = 0;
    
    Object.entries(states).forEach(([agentId, state]) => {
        // 更新情绪指示器
        const emotionIndicator = document.querySelector(`#agent-${agentId} .emotion-indicator`);
        if (emotionIndicator) {
            emotionIndicator.setAttribute('data-emotion', state.emotion);
        }
        
        // 更新角色列表中的情绪文本
        const agentItem = document.getElementById(`agent-item-${agentId}`);
        if (agentItem) {
            const emotionText = agentItem.querySelector('.emotion-text');
            if (emotionText) {
                emotionText.textContent = getEmotionText(state.emotion);
            }
        }
        
        if (state.emotion !== 0) {
            activeCount++;
        }
    });
    
    elements.activeAgents.textContent = activeCount;
}

// 获取情绪文本描述
function getEmotionText(emotion) {
    if (emotion <= -3) return '很沮丧';
    if (emotion <= -1) return '不太好';
    if (emotion === 0) return '中性';
    if (emotion <= 2) return '还不错';
    if (emotion >= 3) return '很开心';
    return '中性';
}

// 添加时间格式化辅助函数
function formatTimestamp(timestamp) {
    if (!timestamp) return '未知时间';
    
    try {
        const date = new Date(timestamp);
        if (!isNaN(date.getTime())) {
            return date.toLocaleTimeString();
        }
        return timestamp;
    } catch (e) {
        return timestamp;
    }
}

// 更新历史面板
function updateHistoryPanel(turns) {
    if (turns.length === 0) {
        elements.historyContent.innerHTML = '<div class="history-placeholder">等待对话开始...</div>';
        return;
    }
    
    elements.historyContent.innerHTML = '';
    
    turns.forEach(turn => {
        const historyItem = document.createElement('div');
        historyItem.className = 'history-item';
        
        // 使用后端返回的时间戳，如果没有则使用默认时间格式
        const timestamp = formatTimestamp(turn.timestamp);
        
        historyItem.innerHTML = `
            <div class="timestamp">${timestamp}</div>
            <div class="speaker">${turn.speaker_name}:</div>
            <div class="message">${turn.message}</div>
        `;
        
        elements.historyContent.appendChild(historyItem);
    });
    
    // 滚动到底部
    elements.historyContent.scrollTop = elements.historyContent.scrollHeight;
}

// 添加辅助函数，用于调整气泡大小
function adjustBubbleSize(bubble, message) {
    // 重置样式以便测量
    bubble.style.width = 'auto';
    bubble.style.maxWidth = '250px';
    
    // 获取文本长度
    const messageLength = message.length;
    
    // 根据文本长度调整气泡大小
    if (messageLength > 100) {
        // 较长文本，使用最大宽度
        bubble.style.width = '250px';
    } else if (messageLength > 50) {
        // 中等长度文本
        bubble.style.width = '200px';
    } else {
        // 短文本，自适应宽度
        bubble.style.width = 'auto';
        bubble.style.minWidth = '120px';
    }
}

// 显示对话气泡
function showSpeechBubble(speakerName, message) {
    // 找到对应的智能体
    const agentId = Object.keys(agentInfo).find(id => agentInfo[id].name === speakerName);
    if (!agentId) return;
    
    const agent = document.getElementById(`agent-${agentId}`);
    if (!agent) return;
    
    // 清除所有其他智能体的说话状态
    document.querySelectorAll('.agent').forEach(a => {
        a.classList.remove('speaking');
        const bubble = a.querySelector('.speech-bubble');
        if (bubble) {
            bubble.style.display = 'none';
        }
    });
    
    // 设置当前智能体为说话状态
    agent.classList.add('speaking');
    
    // 显示对话气泡
    const bubble = agent.querySelector('.speech-bubble');
    const bubbleContent = agent.querySelector('.bubble-content');
    
    if (bubble && bubbleContent) {
        bubbleContent.textContent = message;
        bubble.style.display = 'block';
        
        // 调整气泡大小
        adjustBubbleSize(bubble, message);
        
        // 确保气泡不会超出视图
        const roundtable = document.querySelector('.roundtable');
        if (roundtable) {
            const roundtableRect = roundtable.getBoundingClientRect();
            const bubbleRect = bubble.getBoundingClientRect();
            
            // 检查并调整水平位置
            if (bubbleRect.right > roundtableRect.right) {
                bubble.style.right = '0';
                bubble.style.left = 'auto';
            } else if (bubbleRect.left < roundtableRect.left) {
                bubble.style.left = '0';
                bubble.style.right = 'auto';
            }
        }
        
        // 不再设置自动隐藏的计时器，改为在下一个消息出现时隐藏
    }
    
    // 更新角色列表中的说话状态
    document.querySelectorAll('.agent-item').forEach(item => {
        item.classList.remove('speaking');
    });
    
    const agentItem = document.getElementById(`agent-item-${agentId}`);
    if (agentItem) {
        agentItem.classList.add('speaking');
    }
}

// 开始数据更新
function startDataUpdate() {
    if (updateInterval) {
        clearInterval(updateInterval);
    }
    
    updateInterval = setInterval(async () => {
        if (isRunning && currentSessionId) {
            try {
                // 加载会话数据
                const conversationData = await loadConversationHistory(currentSessionId);
                
                // 检查是否有新消息
                if (conversationData.current_turn > lastTurnCount) {
                    console.log(`检测到新消息：从 ${lastTurnCount} 到 ${conversationData.current_turn}`);
                    
                    // 更新对话显示
                    updateConversationDisplay(conversationData);
                    
                    // 加载并更新智能体状态
                    const agentsData = await loadAgentStates(currentSessionId);
                    updateAgentStates(agentsData);
                    
                    // 重置失败计数
                    failedAttempts = 0;
                }
            } catch (error) {
                console.error('自动更新数据失败:', error);
                showMessage('API连接失败，请检查后端服务', 'error');
                
                // 如果连续失败多次，可以停止轮询
                failedAttempts++;
                if (failedAttempts > 5) {
                    stopDataUpdate();
                    showMessage('已停止自动更新，请手动刷新', 'warning');
                }
            }
        }
    }, 800); // 缩短轮询间隔至800毫秒，提高实时性
}

// 停止数据更新
function stopDataUpdate() {
    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

// 清空历史
function clearHistory() {
    elements.historyContent.innerHTML = '<div class="history-placeholder">历史记录已清空</div>';
}

// 显示消息提示
function showMessage(message, type = 'info') {
    // 创建消息元素
    const messageEl = document.createElement('div');
    messageEl.className = `message-toast message-${type}`;
    messageEl.textContent = message;
    
    // 添加样式
    messageEl.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        border-radius: 6px;
        color: white;
        font-weight: bold;
        z-index: 10000;
        animation: slideInRight 0.3s ease;
    `;
    
    // 根据类型设置背景色
    switch (type) {
        case 'success':
            messageEl.style.background = '#2ecc71';
            break;
        case 'error':
            messageEl.style.background = '#e74c3c';
            break;
        case 'warning':
            messageEl.style.background = '#f39c12';
            break;
        default:
            messageEl.style.background = '#3498db';
    }
    
    document.body.appendChild(messageEl);
    
    // 3秒后移除
    setTimeout(() => {
        messageEl.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            if (messageEl.parentNode) {
                messageEl.parentNode.removeChild(messageEl);
            }
        }, 300);
    }, 3000);
}

// 模拟启动过程
async function simulateStart() {
    return new Promise(resolve => {
        setTimeout(() => {
            resolve();
        }, 1000);
    });
}

// 添加CSS动画
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// 添加API连接检查函数
async function checkApiConnection() {
    const statusDot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.api-status .status-text');
    
    try {
        const response = await fetch(`${API_BASE_URL}/latest-session`);
        
        if (response.ok) {
            statusDot.className = 'status-dot connected';
            statusText.textContent = 'API已连接';
        } else {
            statusDot.className = 'status-dot error';
            statusText.textContent = 'API连接错误';
        }
    } catch (error) {
        statusDot.className = 'status-dot error';
        statusText.textContent = 'API未连接';
    }
}

// 添加重连函数
function setupReconnection() {
    // 每30秒检查一次连接
    setInterval(async () => {
        if (!isRunning) return;
        
        try {
            await checkApiConnection();
            
            // 如果之前停止了轮询但现在API可用，重启轮询
            if (!updateInterval && isRunning) {
                showMessage('API连接已恢复，重新启动数据更新', 'success');
                startDataUpdate();
            }
        } catch (error) {
            console.error('API连接检查失败:', error);
        }
    }, 30000);
} 