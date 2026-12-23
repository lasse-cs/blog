import { Controller } from "@hotwired/stimulus";

import * as d3 from "d3";

type Task = {
    worker: number;
    label: string;
    duration: number;
    start: number;
}

export default class extends Controller {
    static targets = [ "svgContainer" ];

    private margin = { top: 50, left: 50, bottom: 20, right: 50 };
    private width = 500;
    private height = 200;


    declare readonly svgContainerTarget: HTMLElement;

    connect() {
        const dataScript = this.element.querySelector('script[type="application/json"]');
                if (!dataScript) {
            return;
        }

        const tasks: Task[] = JSON.parse(dataScript.textContent);

        const svg = d3.select(this.svgContainerTarget)
            .append("svg")
            .attr("viewBox", `0 0 ${this.width} ${this.height}`);

        const innerHeight = this.height - this.margin.bottom - this.margin.top;
        const innerWidth = this.width - this.margin.left - this.margin.right; 

        const innerChart = svg
            .append("g")
            .attr("transform", `translate(${this.margin.left}, ${this.margin.top})`);

        const timeExtent = [0, d3.max(tasks.map(d => d.start + d.duration)) || 0]
        const timeScale = d3.scaleLinear()
            .domain(timeExtent)
            .range([0, innerWidth]);
        const timeAxis = d3.axisTop(timeScale).tickSize(0).ticks(timeExtent[1] + 1)
        innerChart.append("g")
            .attr("class", "gantt__axis")
            .call(timeAxis);
        innerChart.append("text")
            .text("Time")
            .attr("transform", `translate(${innerWidth / 2}, -30)`)
            .attr("class", "gantt__axis__label")
            .attr("text-align", "middle")
            .attr("fill", "currentColor")
            .attr("font-size", 10);


        const workers = [...new Set(tasks.map(d => d.worker))].sort()
        const workerScale = d3.scaleBand<Number>()
            .domain(workers)
            .range([0, innerHeight])
            .paddingInner(0.2)
            .paddingOuter(0.1);
        const workerAxis = d3.axisLeft(workerScale).tickFormat(value => `Worker ${value}`).tickSize(0);
        innerChart.append("g").attr("class", "gantt__axis").call(workerAxis);

        const boxesAndLabels = innerChart
            .selectAll("g .task")
            .data(tasks)
            .join("g")
            .attr("transform", d => `translate(${timeScale(d.start) + 2}, ${workerScale(d.worker)})`)
            .attr("class", "task");

        boxesAndLabels
            .append("rect")
            .attr("width", d => timeScale(d.duration) - 4)
            .attr("height", workerScale.bandwidth())
            .attr("rx", 5)
            .attr("ry", 5)
            .attr("class", "task__box");

        boxesAndLabels
            .append("text")
            .text(d => d.label)
            .attr("y", workerScale.bandwidth() / 2)
            .attr("x", d => timeScale(d.duration) / 2 - 2)
            .attr("class", "task__label")
            .attr("dominant-baseline", "middle")
            .attr("text-anchor", "middle")
            .attr("fill", "currentColor");
    }
}