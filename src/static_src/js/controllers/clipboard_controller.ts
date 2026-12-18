import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
    static targets = ["source", "status"];
    static classes = ["copied"];
    static values = {
        resetDelay: { type: Number, default: 2000 },
    }

    declare readonly hasSourceTarget: boolean;
    declare readonly sourceTarget: HTMLElement;
    declare readonly statusTarget: HTMLElement;
    declare readonly copiedClass: string;
    declare readonly resetDelayValue: number;

    private timeout: number | null = null;

    connect() {
        this.timeout = null;
    }

    disconnect() {
        this.clearResetTimeout();
    }

    clearResetTimeout() {
        if (this.timeout) {
            clearTimeout(this.timeout);
            this.timeout = null;
        }
    }

    showResult(copied: boolean) {
        this.clearResetTimeout();
        this.element.classList.toggle(this.copiedClass, copied);
        const item = this.hasSourceTarget ? "Code" : "Link";
        this.statusTarget.textContent = copied
            ? `${item} copied to clipboard.`
            : `Could not copy ${item.toLowerCase()} to clipboard.`;

        this.timeout = setTimeout(() => {
            this.element.classList.remove(this.copiedClass);
            this.statusTarget.textContent = "";
        }, this.resetDelayValue);
    }

    async copy(event: Event) {
        event.preventDefault();
        this.statusTarget.textContent = "";
        try {
            const text = this.hasSourceTarget
                ? this.sourceTarget.textContent ?? ""
                : window.location.href;

            await navigator.clipboard.writeText(text);
        } catch {
            this.showResult(false);
            return;
        }
        this.showResult(true);
    }
}
