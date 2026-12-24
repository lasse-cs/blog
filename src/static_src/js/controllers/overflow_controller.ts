import { Controller } from "@hotwired/stimulus";

export default class extends Controller<HTMLElement> {
    private readonly observer = new ResizeObserver(() => this.update());

    connect() {
        this.observer.observe(this.element);
        this.update();
    }

    disconnect() {
        this.observer.disconnect();
        this.element.removeAttribute("tabindex");
    }

    private update() {
        if (this.element.scrollWidth > this.element.clientWidth) {
            this.element.tabIndex = 0;
        } else {
            this.element.removeAttribute("tabindex");
        }
    }
}
