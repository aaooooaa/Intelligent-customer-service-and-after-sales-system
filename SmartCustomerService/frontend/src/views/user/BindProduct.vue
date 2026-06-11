<template>
  <div class="bind-product-container">
    <el-card>
      <template #header>
        <span>绑定产品</span>
      </template>
      
      <el-steps :active="step" align-center class="steps">
        <el-step title="输入序列号" />
        <el-step title="确认产品信息" />
        <el-step title="绑定成功" />
      </el-steps>

      <div class="step-content">
        <div v-if="step === 0" class="step1">
          <el-alert
            title="序列号格式说明"
            type="info"
            :closable="false"
            style="margin-bottom: 20px; max-width: 500px;"
          >
            <p>格式：SN-{型号缩写}-{年月}{4位随机数}</p>
            <p>示例：SN-DM14-2026051234</p>
            <p>您可以在产品包装盒或产品背面标签上找到序列号</p>
          </el-alert>

          <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
            <el-form-item label="产品序列号" prop="serial_number">
              <el-input 
                v-model="form.serial_number" 
                placeholder="请输入产品序列号，如：SN-DM14-2024051234"
                style="width: 400px;"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="queryProduct" :loading="querying">
                查询产品
              </el-button>
            </el-form-item>
          </el-form>
        </div>

        <div v-if="step === 1" class="step2">
          <el-alert
            v-if="productInfo"
            :title="productInfo.is_valid ? '产品信息已找到' : '产品信息无效'"
            :type="productInfo.is_valid ? 'success' : 'error'"
            style="margin-bottom: 20px;"
          />
          
          <el-descriptions :column="2" border v-if="productInfo">
            <el-descriptions-item label="产品名称">{{ productInfo.product_name }}</el-descriptions-item>
            <el-descriptions-item label="型号">{{ productInfo.model_number }}</el-descriptions-item>
            <el-descriptions-item label="价格">¥{{ productInfo.price }}</el-descriptions-item>
            <el-descriptions-item label="保修期">{{ productInfo.warranty_period }}个月</el-descriptions-item>
          </el-descriptions>

          <el-form :model="bindForm" ref="bindFormRef" label-width="100px" style="margin-top: 20px;">
            <el-form-item label="购买日期" prop="purchase_date">
              <el-date-picker 
                v-model="bindForm.purchase_date" 
                type="date" 
                placeholder="选择购买日期"
                style="width: 200px;"
              />
            </el-form-item>
          </el-form>

          <div style="margin-top: 20px;">
            <el-button @click="step = 0">上一步</el-button>
            <el-button type="primary" @click="confirmBind" :loading="binding">
              确认绑定
            </el-button>
          </div>
        </div>

        <div v-if="step === 2" class="step3">
          <el-result
            icon="success"
            title="绑定成功"
            sub-title="产品已成功绑定到您的账户"
          >
            <template #extra>
              <el-button type="primary" @click="goToProducts">查看我的产品</el-button>
              <el-button @click="resetStep">继续绑定</el-button>
            </template>
          </el-result>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProductInfoBySerial, bindProduct } from '../../api/binding'

const router = useRouter()
const step = ref(0)
const querying = ref(false)
const binding = ref(false)
const formRef = ref(null)
const bindFormRef = ref(null)

const form = reactive({
  serial_number: ''
})

const bindForm = reactive({
  purchase_date: ''
})

const productInfo = ref(null)

const rules = {
  serial_number: [
    { required: true, message: '请输入序列号', trigger: 'blur' },
    { pattern: /^SN-[A-Z0-9]{2,6}-\d{8,10}$/, message: '序列号格式不正确', trigger: 'blur' }
  ]
}

async function queryProduct() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  querying.value = true
  try {
    const res = await getProductInfoBySerial(form.serial_number)
    productInfo.value = res
    step.value = 1
  } catch (error) {
    if (error.message) {
      ElMessage.error(error.message)
    } else {
      ElMessage.error('产品不存在或序列号无效')
    }
  } finally {
    querying.value = false
  }
}

async function confirmBind() {
  if (!bindForm.purchase_date) {
    ElMessage.warning('请选择购买日期')
    return
  }

  binding.value = true
  try {
    await bindProduct({
      serial_number: form.serial_number,
      purchase_date: bindForm.purchase_date
    })
    step.value = 2
  } catch (error) {
    if (error.message) {
      ElMessage.error(error.message)
    } else {
      ElMessage.error('绑定失败')
    }
  } finally {
    binding.value = false
  }
}

function goToProducts() {
  router.push('/user/products')
}

function resetStep() {
  step.value = 0
  form.serial_number = ''
  bindForm.purchase_date = ''
  productInfo.value = null
}
</script>

<style scoped>
.bind-product-container {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

.steps {
  margin-bottom: 40px;
}

.step-content {
  min-height: 300px;
}

.step1, .step2, .step3 {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 40px;
}
</style>
