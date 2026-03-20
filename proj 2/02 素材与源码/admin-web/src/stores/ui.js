import { defineStore } from "pinia";

export const useUiStore = defineStore("ui", {
  state: () => ({
    errorMessage: "",
    requestId: "",
    visible: false,
  }),
  actions: {
    showError(message, requestId = "") {
      this.errorMessage = message;
      this.requestId = requestId;
      this.visible = true;
    },
    clearError() {
      this.errorMessage = "";
      this.requestId = "";
      this.visible = false;
    },
  },
});
