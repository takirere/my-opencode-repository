<template>
  <div :class="['layout', roleClass]" v-if="!isLoginPage">
    <header class="mobile-topbar">
      <span class="mobile-topbar-title">{{ appTitle }}</span>
      <button class="mobile-logout" @click="logout">切换/退出</button>
    </header>
    <aside class="sidebar">
      <h1>时空回响</h1>
      <p class="hint">{{ roleHint }}</p>
      <div v-if="auth.isCaregiver" class="patient-switcher">
        <label for="patient-id-select">当前照护对象</label>
        <div class="switch-row" v-if="auth.linkedPatients.length">
          <select id="patient-id-select" v-model.number="selectedPatientId">
            <option v-for="item in auth.linkedPatients" :key="item.user_id" :value="item.user_id">
              {{ item.real_name || item.username }} (ID: {{ item.user_id }})
            </option>
          </select>
          <button class="mini" @click="applyPatient">切换</button>
        </div>
        <div class="switch-row" v-else>
          <input v-model.number="selectedPatientId" type="number" min="1" />
          <button class="mini" @click="applyPatient">切换</button>
        </div>
      </div>

      <div v-if="!auth.isCaregiver" class="nav-group">
        <div class="nav-group-title">训练空间</div>
        <router-link to="/">时光信箱</router-link>
        <router-link to="/memory-video">记忆影像</router-link>
      </div>

      <div v-if="auth.isCaregiver" class="nav-group">
        <div class="nav-group-title">管理空间</div>
        <router-link to="/care-plan">档案与策略</router-link>
        <router-link to="/care-dashboard">可视化大屏</router-link>
        <router-link to="/overview">家属看板</router-link>
        <router-link to="/history">患者记录</router-link>
        <router-link to="/media">素材库</router-link>
        <router-link to="/projector">放映任务</router-link>
        <router-link to="/system">系统配置</router-link>
      </div>
      <button class="logout" @click="logout">退出登录</button>
    </aside>
    <main class="content">
      <div v-if="ui.visible" class="global-error">
        <div>
          <strong>请求异常：</strong>{{ ui.errorMessage }}
          <span v-if="ui.requestId">（request_id: {{ ui.requestId }}）</span>
        </div>
        <button class="mini" @click="ui.clearError()">关闭</button>
      </div>
      <router-view />
    </main>
    <nav v-if="auth.isCaregiver" class="mobile-nav">
      <router-link to="/care-plan">策略</router-link>
      <router-link to="/care-dashboard">大屏</router-link>
      <router-link to="/overview">看板</router-link>
      <router-link to="/history">记录</router-link>
      <router-link to="/system">设置</router-link>
      <div class="mobile-patient">
        患者ID
        <select v-if="auth.linkedPatients.length" v-model.number="selectedPatientId">
          <option v-for="item in auth.linkedPatients" :key="`m-${item.user_id}`" :value="item.user_id">
            {{ item.user_id }}
          </option>
        </select>
        <input v-else v-model.number="selectedPatientId" type="number" min="1" />
        <button class="mini" @click="applyPatient">切换</button>
      </div>
    </nav>
    <nav v-else class="mobile-nav patient-nav">
      <router-link to="/">信箱</router-link>
      <router-link to="/memory-video">影像</router-link>
    </nav>
  </div>
  <main class="login-shell" v-else>
    <router-view />
  </main>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useUiStore } from "./stores/ui";
import { useAuthStore } from "./stores/auth";

const router = useRouter();
const route = useRoute();
const isLoginPage = computed(() => route.path === "/login");
const ui = useUiStore();
const auth = useAuthStore();
const roleHint = computed(() => (auth.isCaregiver ? "家属空间" : "患者空间"));
const appTitle = computed(() => `时空回响 · ${roleHint.value}`);
const roleClass = computed(() => (auth.isCaregiver ? "role-caregiver" : "role-patient"));
const selectedPatientId = ref(auth.activePatientId || 1);

watch(
  () => auth.activePatientId,
  (value) => {
    selectedPatientId.value = value || 1;
  }
);

onMounted(() => {
  if (auth.isCaregiver && !auth.linkedPatients.length) {
    auth.loadLinkedPatients().catch(() => {
      // unified global error handling in api client
    });
  }
});

function applyPatient() {
  const nextId = Number(selectedPatientId.value || 1);
  auth.setActivePatient(nextId);
}

function logout() {
  auth.logout();
  router.push("/login");
}
</script>
