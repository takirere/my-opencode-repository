import { createRouter, createWebHashHistory, createWebHistory } from "vue-router";
import { getRole, getToken } from "../api/client";
import LoginView from "../views/LoginView.vue";
import OverviewView from "../views/OverviewView.vue";
import MediaView from "../views/MediaView.vue";
import ProjectorView from "../views/ProjectorView.vue";
import SystemConfigView from "../views/SystemConfigView.vue";
import MailboxView from "../views/MailboxView.vue";
import SessionHistoryView from "../views/SessionHistoryView.vue";
import PatientProjectorView from "../views/PatientProjectorView.vue";
import CareDashboardView from "../views/CareDashboardView.vue";
import CarePlanSetupView from "../views/CarePlanSetupView.vue";

const routes = [
  { path: "/login", component: LoginView },
  { path: "/", component: MailboxView, meta: { auth: true } },
  { path: "/memory-video", component: PatientProjectorView, meta: { auth: true, roles: ["PATIENT"] } },
  { path: "/history", component: SessionHistoryView, meta: { auth: true } },
  { path: "/care-dashboard", component: CareDashboardView, meta: { auth: true, roles: ["CAREGIVER"] } },
  { path: "/care-plan", component: CarePlanSetupView, meta: { auth: true, roles: ["CAREGIVER"] } },
  { path: "/overview", component: OverviewView, meta: { auth: true, roles: ["CAREGIVER"] } },
  { path: "/media", component: MediaView, meta: { auth: true, roles: ["CAREGIVER"] } },
  { path: "/projector", component: ProjectorView, meta: { auth: true, roles: ["CAREGIVER"] } },
  { path: "/system", component: SystemConfigView, meta: { auth: true, roles: ["CAREGIVER"] } },
];

const isNativeApp = ["capacitor:", "file:"].includes(window.location.protocol);

const router = createRouter({
  history: isNativeApp ? createWebHashHistory() : createWebHistory(),
  routes,
});

router.beforeEach((to) => {
  const token = getToken();
  const role = getRole();
  if (to.meta.auth && !token) {
    return "/login";
  }
  if (to.path === "/login" && token) {
    return "/";
  }

  const allowedRoles = to.meta?.roles || [];
  if (allowedRoles.length && !allowedRoles.includes(role)) {
    return "/";
  }

  return true;
});

export default router;
