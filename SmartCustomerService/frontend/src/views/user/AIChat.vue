<template>
  <div class="chat-container">
    <el-card class="chat-card">
      <template #header>
        <div class="chat-header">
          <div class="header-left">
            <el-icon :size="20" color="#409EFF"><ChatDotRound /></el-icon>
            <span>大麦智能客服</span>
          </div>
          <div class="header-right">
            <el-tag type="success" size="small">在线</el-tag>
          </div>
        </div>
      </template>

      <div class="chat-messages" ref="messagesRef">
        <div 
          v-for="msg in messages" 
          :key="msg.message_id"
          :class="['message', msg.sender_type]"
        >
          <div class="message-avatar" v-if="msg.sender_type === 'ai'">
            <el-icon><Service /></el-icon>
          </div>
          <div class="message-content">
            <div class="message-bubble">{{ msg.message_content }}</div>
            <div class="message-time">{{ msg.created_at }}</div>
          </div>
          <div class="message-avatar" v-if="msg.sender_type === 'user'">
            <el-icon><User /></el-icon>
          </div>
        </div>
        
        <div v-if="isTyping" class="message ai">
          <div class="message-avatar">
            <el-icon><Service /></el-icon>
          </div>
          <div class="message-content">
            <div class="message-bubble typing">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
            </div>
          </div>
        </div>
      </div>

      <div class="chat-input">
        <el-input
          v-model="inputMessage"
          type="textarea"
          :rows="2"
          placeholder="请输入您的问题，AI客服将为您服务..."
          @keydown.enter.ctrl="sendMessage"
          resize="none"
        />
        <div class="input-actions">
          <span class="hint">按 Ctrl+Enter 发送</span>
          <el-button type="primary" @click="sendMessage" :disabled="!inputMessage.trim()">
            发送
          </el-button>
        </div>
      </div>
    </el-card>

    <el-card class="quick-questions">
      <template #header>
        <span>快捷问题</span>
      </template>
      <div class="quick-list">
        <el-tag 
          v-for="q in quickQuestions" 
          :key="q" 
          class="quick-item"
          @click="askQuestion(q)"
        >
          {{ q }}
        </el-tag>
      </div>
    </el-card>

    <el-dialog v-model="repairDialogVisible" title="创建维修工单" width="500px">
      <el-form :model="repairForm" label-width="100px">
        <el-form-item label="选择产品">
          <el-select v-model="repairForm.binding_id" placeholder="请选择产品" style="width: 100%;">
            <el-option 
              v-for="p in availableProducts" 
              :key="p.binding_id" 
              :label="p.product_name" 
              :value="p.binding_id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="故障类型">
          <el-input v-model="repairForm.fault_type" placeholder="如：屏幕、电池、按键等" />
        </el-form-item>
        <el-form-item label="故障描述">
          <el-input v-model="repairForm.fault_description" type="textarea" :rows="3" placeholder="请详细描述故障情况" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="repairDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRepairOrder" :loading="submitting">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatDotRound, Service, User } from '@element-plus/icons-vue'
import { sendMessage as apiSendMessage, createChatSession } from '../../api/chat'
import request from '../../api/request'

const messagesRef = ref(null)
const inputMessage = ref('')
const isTyping = ref(false)
const currentSessionId = ref(null)
const repairDialogVisible = ref(false)
const submitting = ref(false)
const availableProducts = ref([])

const messages = reactive([])

const repairForm = reactive({
  binding_id: null,
  fault_type: '',
  fault_description: ''
})

const quickQuestions = [
  '查询我的产品信息',
  '查询保修状态',
  '如何申请维修',
  '我的维修单进度',
  '如何绑定新产品'
]

onMounted(async () => {
  await initSession()
})

async function initSession() {
  try {
    const res = await createChatSession()
    currentSessionId.value = res.session_id
    
    messages.push({
      message_id: 0,
      sender_type: 'ai',
      message_content: '您好！我是大麦智能客服，请问有什么可以帮您？您可以：\n1. 查询您的产品信息\n2. 了解保修状态\n3. 申请维修服务\n4. 咨询其他问题',
      created_at: new Date().toLocaleString()
    })
  } catch (error) {
    console.error('初始化会话失败', error)
  }
}

async function sendMessage() {
  const content = inputMessage.value.trim()
  if (!content) return

  messages.push({
    message_id: Date.now(),
    sender_type: 'user',
    message_content: content,
    created_at: new Date().toLocaleString()
  })
  
  inputMessage.value = ''
  await scrollToBottom()
  
  isTyping.value = true
  try {
    const res = await apiSendMessage({
      session_id: currentSessionId.value,
      message_content: content
    })
    
    messages.push({
      message_id: Date.now(),
      sender_type: 'ai',
      message_content: res.reply,
      created_at: new Date().toLocaleString(),
      skills_invoked: res.skills_invoked
    })
    
    if (res.products && res.products.length > 0) {
      availableProducts.value = res.products
      repairForm.binding_id = res.products[0].binding_id
      repairDialogVisible.value = true
    }
  } catch (error) {
    ElMessage.error('发送失败，请重试')
  } finally {
    isTyping.value = false
    await scrollToBottom()
  }
}

async function askQuestion(question) {
  inputMessage.value = question
  await sendMessage()
}

async function submitRepairOrder() {
  if (!repairForm.binding_id || !repairForm.fault_type || !repairForm.fault_description) {
    ElMessage.warning('请填写完整信息')
    return
  }

  submitting.value = true
  try {
    const res = await request.post('/chat/create-repair', repairForm)
    ElMessage.success('维修工单创建成功')
    repairDialogVisible.value = false
    
    messages.push({
      message_id: Date.now(),
      sender_type: 'ai',
      message_content: `您的维修工单已创建成功！\n工单号：${res.order_number}\n我们会尽快处理，请保持电话畅通。`,
      created_at: new Date().toLocaleString()
    })
    
    await scrollToBottom()
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    submitting.value = false
  }
}

async function scrollToBottom() {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}
</script>

<style scoped>
.chat-container {
  display: flex;
  gap: 20px;
  height: calc(100vh - 140px);
  padding: 20px;
  overflow: hidden;
}

.chat-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 20px;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: bold;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 0;
  min-height: 0;
}

.message {
  display: flex;
  margin-bottom: 20px;
  align-items: flex-start;
}

.message.user {
  flex-direction: row-reverse;
}

.message.system {
  justify-content: center;
}

.message.system .message-content {
  text-align: center;
}

.message.system .message-bubble {
  background: #f0f0f0;
  color: #666;
  font-size: 12px;
}

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #409EFF;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.message.user .message-avatar {
  background: #67C23A;
}

.message-content {
  max-width: 70%;
  margin: 0 15px;
}

.message-bubble {
  background: #f5f5f5;
  padding: 12px 16px;
  border-radius: 10px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.message.user .message-bubble {
  background: #409EFF;
  color: white;
}

.message-time {
  font-size: 12px;
  color: #999;
  margin-top: 5px;
}

.message.user .message-time {
  text-align: right;
}

.typing .dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #999;
  animation: bounce 1.4s infinite ease-in-out;
}

.typing .dot:nth-child(1) { animation-delay: -0.32s; }
.typing .dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.chat-input {
  border-top: 1px solid #eee;
  padding-top: 15px;
  flex-shrink: 0;
  background: white;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
}

.hint {
  font-size: 12px;
  color: #999;
}

.quick-questions {
  width: 300px;
  flex-shrink: 0;
}

.quick-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.quick-item {
  cursor: pointer;
}

.quick-item:hover {
  opacity: 0.8;
}
</style>
