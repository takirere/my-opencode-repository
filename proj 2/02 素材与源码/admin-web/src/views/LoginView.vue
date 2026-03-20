<template>
  <section class="card login-card login-card-enhanced">
    <h2>时空回响 · 统一空间</h2>
    <p class="hint">请选择身份并登录，患者进入训练空间，家属进入管理空间。</p>
    <div class="login-role-cards">
      <button class="login-role-card patient" @click="usePatientDemo">
        <strong>长辈入口</strong>
        <span>patient_demo / 12345678</span>
      </button>
      <button class="login-role-card caregiver" @click="useCaregiverDemo">
        <strong>家属入口</strong>
        <span>caregiver_demo / 12345678</span>
      </button>
    </div>
    <label>用户名</label>
    <input v-model="username" placeholder="请输入用户名" />
    <label>密码</label>
    <input v-model="password" type="password" placeholder="请输入密码" />
    <button @click="doLogin">登录并进入</button>
    <p v-if="error" class="error">{{ error }}</p>
  </section>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { API_BASE, login, setActivePatientId, setSession } from "../api/client";
import { useAuthStore } from "../stores/auth";

const router = useRouter();
const auth = useAuthStore();
const username = ref("caregiver_demo");
const password = ref("12345678");
const error = ref("");

function usePatientDemo() {
  username.value = "patient_demo";
  password.value = "12345678";
}

function useCaregiverDemo() {
  username.value = "caregiver_demo";
  password.value = "12345678";
}

  async function doLogin() {
  error.value = "";
  try {
    const data = await login(username.value, password.value);
    setSession({ ...data, username: username.value });
    if (data.role === "PATIENT") {
      setActivePatientId(data.user_id);
    }
    auth.hydrateFromStorage();
    if (data.role === "CAREGIVER") {
      router.push("/overview");
    } else {
      router.push("/");
    }
  } catch (e) {
    if (e.message === "Network Error" || e.code === "ERR_NETWORK") {
      error.value = `登录失败：无法连接到服务器 (${API_BASE})，请检查后端是否已启动`;
    } else if (e.response && e.response.status === 401) {
      error.value = "登录失败：账号或密码错误";
    } else {
      error.value = "登录失败：" + (e.response?.data?.detail || e.message || "请检查账号密码");
    }
    console.error("Login Error:", e);
  }
}
</script>
