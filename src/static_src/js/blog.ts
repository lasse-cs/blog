import "../css/blog.css";

import { application } from "./application.js";

import NavController from "./controllers/nav_controller.js";
import OverflowController from "./controllers/overflow_controller.js";
import ThemeController from "./controllers/theme_controller.js";
import ClipboardController from "./controllers/clipboard_controller.js"
import ReadingProgressController from "./controllers/reading_progress_controller.js"

application.register("nav", NavController);
application.register("overflow", OverflowController);
application.register("theme", ThemeController);
application.register("clipboard", ClipboardController);
application.register("reading-progress", ReadingProgressController);
