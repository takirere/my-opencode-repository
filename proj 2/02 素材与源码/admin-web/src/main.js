import { createApp } from "vue";
import { createPinia } from "pinia";
import VCalendar from "v-calendar";
import App from "./App.vue";
import router from "./router";
import "./styles.css";
import "v-calendar/style.css";
import { useAuthStore } from "./stores/auth";

const app = createApp(App);
const pinia = createPinia();
app.use(pinia);
app.use(VCalendar, {});

const auth = useAuthStore(pinia);
auth.hydrateFromStorage();
if (auth.isLoggedIn) {
  auth.refreshMe().catch(() => {
    auth.logout();
  });
}

app.use(router).mount("#app");
