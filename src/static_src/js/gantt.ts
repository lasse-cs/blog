import "../css/gantt.css";
import { application } from "./application.js";
import GanttController from "./controllers/gantt_controller.js";

application.register("gantt", GanttController);
