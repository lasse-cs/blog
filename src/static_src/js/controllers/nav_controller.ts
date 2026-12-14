import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
    static targets = [ "button" ]

    declare readonly buttonTarget: HTMLButtonElement;
    declare readonly hasButtonTarget: boolean;

    buttonTargetConnected(button: HTMLButtonElement) {
        button.hidden = false;
    }

    buttonTargetDisconnected(button: HTMLButtonElement) {
        button.hidden = true;
        button.setAttribute("aria-expanded", "false");
    }

    close() {
        if (this.hasButtonTarget && this.buttonTarget.getAttribute("aria-expanded") === "true") {
            this.buttonTarget.setAttribute("aria-expanded", "false");
            this.buttonTarget.focus();
        }
    }

    toggle() {
        const expandedState = this.buttonTarget.getAttribute("aria-expanded");
        this.buttonTarget.setAttribute("aria-expanded", expandedState === "true" ? "false" : "true");
    }
}
