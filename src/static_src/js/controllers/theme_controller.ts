import { Controller } from "@hotwired/stimulus"

export default class extends Controller<HTMLHtmlElement> {
    static targets = ["scheme", "darkColor", "button", "label"];

    declare readonly schemeTarget: HTMLMetaElement;
    declare readonly darkColorTarget: HTMLMetaElement;
    declare readonly hasButtonTarget: boolean;
    declare readonly buttonTarget: HTMLButtonElement;
    declare readonly labelTarget: HTMLSpanElement;
    declare readonly hasLabelTarget: boolean;

    private system = window.matchMedia("(prefers-color-scheme: dark)");

    connect() {
        this.updateLabel();
        if (this.hasButtonTarget) this.buttonTarget.hidden = false;
        this.system.addEventListener("change", this.updateLabel);
    }

    disconnect() {
        if (this.hasButtonTarget) this.buttonTarget.hidden = true;
        this.system.removeEventListener("change", this.updateLabel);
    }

    private get systemTheme() {
        return this.system.matches ? "dark" : "light";
    }

    private get nextTheme() {
        const current = this.schemeTarget.content === "light dark" ? this.systemTheme : this.schemeTarget.content;
        return current === "dark" ? "light" : "dark";
    }

    private updateLabel = () => {
        if (this.hasLabelTarget) {
            this.labelTarget.textContent = `Switch to ${this.nextTheme} theme`;
        }
    };

    sync(event: StorageEvent) {
        if (event.storageArea === localStorage && (event.key === "theme" || event.key === null)) {
            this.applyTheme(localStorage.getItem("theme"));
        }
    }

    toggle() {
        const next = this.nextTheme;
        const theme = next === this.systemTheme ? null : next;
        const update = () => {
            this.applyTheme(theme);
            try {
                if (theme) localStorage.setItem("theme", theme);
                else localStorage.removeItem("theme");
            } catch { /* The override still applies to this page. */ }
        };
        if (!document.startViewTransition || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            update();
        } else {
            const rect = this.buttonTarget.getBoundingClientRect();

            const x = rect.left + rect.width / 2;
            const y = rect.top + rect.height / 2;

            const xPercent = (x / window.innerWidth) * 100;
            const yPercent = (y / window.innerHeight) * 100;

            this.element.style.setProperty("--x", `${xPercent}%`);
            this.element.style.setProperty("--y", `${yPercent}%`);

            this.element.style.viewTransitionName = "theme-switch";
            const transition = document.startViewTransition(update);
            transition.finished.finally(() => this.element.style.viewTransitionName = "");
        }
    }

    private applyTheme(theme: string | null) {
        this.schemeTarget.content = theme === "light" || theme === "dark" ? theme : "light dark";
        this.darkColorTarget.media = theme === "dark" ? "all" : theme === "light" ? "not all" : this.system.media;
        this.updateLabel();
    }
}
