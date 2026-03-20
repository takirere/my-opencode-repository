import { defineStore } from "pinia";
import {
  clearSession,
  fetchLinkedPatients,
  fetchMe,
  getActivePatientId,
  getRole,
  getToken,
  getUserId,
  getUsername,
  setSession,
  setActivePatientId,
} from "../api/client";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    token: getToken(),
    role: getRole(),
    userId: getUserId(),
    username: getUsername(),
    activePatientId: getActivePatientId(),
    linkedPatients: [],
    ready: false,
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    isCaregiver: (state) => state.role === "CAREGIVER",
    isPatient: (state) => state.role === "PATIENT",
    patientContextId: (state) => (state.isPatient ? state.userId || 1 : state.activePatientId || 1),
  },
  actions: {
    hydrateFromStorage() {
      this.token = getToken();
      this.role = getRole();
      this.userId = getUserId();
      this.username = getUsername();
      this.activePatientId = getActivePatientId();
      this.ready = true;
    },
    async refreshMe() {
      if (!this.token) return;
      const me = await fetchMe();
      this.userId = me.user_id;
      this.username = me.username;
      this.role = me.role;
      setSession({
        access_token: this.token,
        role: me.role,
        user_id: me.user_id,
        username: me.username,
      });
      if (this.role === "PATIENT") {
        this.activePatientId = me.user_id;
        setActivePatientId(me.user_id);
      }
      if (this.role === "CAREGIVER") {
        await this.loadLinkedPatients();
      }
    },
    async loadLinkedPatients() {
      if (!this.isCaregiver || !this.token) {
        this.linkedPatients = [];
        return;
      }
      const data = await fetchLinkedPatients();
      this.linkedPatients = data.items || [];
      if (this.linkedPatients.length && !this.linkedPatients.some((x) => x.user_id === this.activePatientId)) {
        this.setActivePatient(this.linkedPatients[0].user_id);
      }
    },
    setActivePatient(patientUserId) {
      const id = Number(patientUserId || 1);
      this.activePatientId = id > 0 ? id : 1;
      setActivePatientId(this.activePatientId);
    },
    logout() {
      clearSession();
      this.token = "";
      this.role = "";
      this.userId = 0;
      this.username = "";
      this.activePatientId = 1;
      this.linkedPatients = [];
    },
  },
});
