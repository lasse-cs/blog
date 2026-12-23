import { Controller } from "@hotwired/stimulus";
import * as d3 from "d3";

type Task = {
    worker: number;
    label: string;
    duration: number;
    start: number;
};

export default class extends Controller {
    static targets = ["svgContainer"];

    declare readonly svgContainerTarget: HTMLElement;
    private observer?: ResizeObserver;

    connect() {
        const data = this.element.querySelector('script[type="application/json"]');
        if (!data) return;

        const tasks: Task[] = JSON.parse(data.textContent);
        if (!tasks.length) return;

        let previousWidth = 0;
        this.observer = new ResizeObserver(([entry]) => {
            const width = Math.floor(entry.contentRect.width);
            if (width === previousWidth) return;
            previousWidth = width;
            if (width > 0) this.render(tasks, width);
        });
        this.observer.observe(this.svgContainerTarget);
    }

    disconnect() {
        this.observer?.disconnect();
    }

    private render(tasks: Task[], width: number) {
        const workers = [...new Set(tasks.map(d => d.worker))].sort(d3.ascending);
        const end = d3.max(tasks, d => d.start + d.duration) ?? 0;
        const top = 32;
        const height = workers.length * 44;
        const worker = d3.scaleBand<number>()
            .domain(workers)
            .range([0, height])
            .paddingInner(0.16)
            .paddingOuter(0.08);

        const container = this.svgContainerTarget;
        container.replaceChildren();
        const svg = d3.select(container).append("svg")
            .attr("role", "img")
            .attr("height", top + height);
        svg.append("title").text("Task schedule by worker");
        svg.append("desc").text(tasks.map(d =>
            `Worker ${d.worker}: ${d.label} from ${d.start} to ${d.start + d.duration}.`
        ).join(" "));

        const plot = svg.append("g");
        const names = plot.append("g").selectAll<SVGTextElement, number>("text")
            .data(workers).join("text")
            .attr("class", "gantt__worker")
            .attr("x", -12)
            .attr("y", d => worker(d)! + worker.bandwidth() / 2)
            .attr("text-anchor", "end")
            .attr("dominant-baseline", "middle")
            .text(d => `Worker ${d}`);
        const left = Math.ceil(d3.max(names.nodes(), node => node.getComputedTextLength()) ?? 0) + 14;
        plot.attr("transform", `translate(${left}, ${top})`);

        const lanes = plot.append("g").selectAll("rect")
            .data(workers).join("rect")
            .attr("class", "gantt__lane")
            .attr("y", d => worker(d)!)
            .attr("height", worker.bandwidth())
            .attr("rx", 4);
        const axis = plot.append("g").attr("class", "gantt__axis");
        const bars = plot.append("g").selectAll("g")
            .data(tasks).join("g");
        const boxes = bars.append("rect")
            .attr("class", "gantt__box")
            .attr("height", worker.bandwidth())
            .attr("rx", 4);
        const labels = bars.append("text")
            .attr("class", "gantt__label")
            .attr("y", worker.bandwidth() / 2)
            .attr("dominant-baseline", "middle")
            .attr("text-anchor", "middle")
            .text(d => d.label);

        // Keep the time scale proportional even when a short task needs extra room.
        const minUnit = d3.max(labels.nodes(), (node, i) =>
            tasks[i].duration > 0 ? (node.getComputedTextLength() + 12) / tasks[i].duration : 0
        ) ?? 0;
        const right = Math.max(14, String(end).length * 5);
        const plotWidth = Math.max(width - left - right, Math.ceil(minUnit * end), 64);
        const time = d3.scaleLinear().domain([0, end]).range([0, plotWidth]);
        svg.attr("width", left + plotWidth + right);
        lanes.attr("width", plotWidth);

        const tickCount = Math.max(1, Math.min(end, Math.floor(plotWidth / 36)));
        const ticks = time.ticks(tickCount).filter(t => time(end) - time(t) >= 24);
        ticks.push(end);
        axis.call(d3.axisTop(time).tickValues(ticks).tickSize(-height).tickPadding(8));
        plot.append("text")
            .attr("class", "gantt__time")
            .attr("text-anchor", "end")
            .attr("x", -12)
            .attr("y", -8)
            .text("Time");

        bars.attr("transform", d => `translate(${time(d.start)}, ${worker(d.worker)})`);
        boxes.attr("x", 1.5).attr("width", d => Math.max(0, time(d.duration) - 3));
        labels.attr("x", d => time(d.duration) / 2);
    }
}
