import "../css/activity.css";
import { application } from "./application.js";
import ActivityController from "./controllers/activity_controller.js";

application.register("activity", ActivityController);
