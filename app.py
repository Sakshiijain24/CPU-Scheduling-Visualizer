
import streamlit as st
import pandas as pd
import plotly.graph_objects as go


# --------------------------------------------------
# 1. FCFS - First Come First Serve
# --------------------------------------------------
def fcfs(processes):
    jobs = sorted(processes, key=lambda p: (p["arrival"], p["id"]))
    return non_preemptive(jobs, "fcfs")


# --------------------------------------------------
# 2. SJF - Shortest Job First (Non-preemptive)
# --------------------------------------------------
def sjf(processes):
    return non_preemptive(processes, "sjf")


# --------------------------------------------------
# 3. Priority Scheduling (Non-preemptive)
# Lower number means higher priority
# --------------------------------------------------
def priority_scheduling(processes):
    return non_preemptive(processes, "priority")


# --------------------------------------------------
# Common logic for non-preemptive algorithms
# --------------------------------------------------
def non_preemptive(processes, algorithm):
    jobs = [p.copy() for p in processes]
    remaining = jobs.copy()
    schedule = []
    time = 0

    while remaining:
        available = [p for p in remaining if p["arrival"] <= time]

        if not available:
            next_arrival = min(p["arrival"] for p in remaining)
            schedule.append({
                "process": "Idle",
                "start": time,
                "end": next_arrival
            })
            time = next_arrival
            continue

        if algorithm == "fcfs":
            chosen = min(available, key=lambda p: (p["arrival"], p["id"]))

        elif algorithm == "sjf":
            chosen = min(available, key=lambda p: (p["burst"], p["arrival"], p["id"]))

        else:
            chosen = min(available, key=lambda p: (p["priority"], p["arrival"], p["id"]))

        start = time
        end = time + chosen["burst"]

        schedule.append({
            "process": chosen["id"],
            "start": start,
            "end": end
        })

        time = end
        remaining.remove(chosen)

    return schedule


# --------------------------------------------------
# 4. Round Robin
# --------------------------------------------------
def round_robin(processes, quantum):
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than zero.")

    jobs = sorted(processes, key=lambda p: (p["arrival"], p["id"]))
    remaining = {p["id"]: p["burst"] for p in jobs}
    schedule = []
    ready_queue = []
    time = 0
    index = 0

    while index < len(jobs) or ready_queue:

        # Add processes that have arrived
        while index < len(jobs) and jobs[index]["arrival"] <= time:
            ready_queue.append(jobs[index])
            index += 1

        # CPU idle if no process is ready
        if not ready_queue:
            next_arrival = jobs[index]["arrival"]

            schedule.append({
                "process": "Idle",
                "start": time,
                "end": next_arrival
            })

            time = next_arrival

            while index < len(jobs) and jobs[index]["arrival"] <= time:
                ready_queue.append(jobs[index])
                index += 1

        if not ready_queue:
            continue

        current = ready_queue.pop(0)
        pid = current["id"]

        start = time
        execution = min(quantum, remaining[pid])
        time += execution
        remaining[pid] -= execution

        schedule.append({
            "process": pid,
            "start": start,
            "end": time
        })

        # Add newly arrived processes before re-queueing current
        while index < len(jobs) and jobs[index]["arrival"] <= time:
            ready_queue.append(jobs[index])
            index += 1

        if remaining[pid] > 0:
            ready_queue.append(current)

    return schedule


# --------------------------------------------------
# Calculate performance metrics
# --------------------------------------------------
def calculate_metrics(processes, schedule):
    result = []

    for p in processes:
        pid = p["id"]
        arrival = p["arrival"]
        burst = p["burst"]

        segments = [s for s in schedule if s["process"] == pid]

        completion = max(s["end"] for s in segments)
        first_start = min(s["start"] for s in segments)

        turnaround = completion - arrival
        waiting = turnaround - burst
        response = first_start - arrival

        result.append({
            "Process": pid,
            "Arrival Time": arrival,
            "Burst Time": burst,
            "Completion Time": completion,
            "Turnaround Time": turnaround,
            "Waiting Time": waiting,
            "Response Time": response
        })

    return pd.DataFrame(result)


# --------------------------------------------------
# Draw Gantt chart
# --------------------------------------------------
def draw_gantt(schedule):
    fig = go.Figure()

    for segment in schedule:
        start = segment["start"]
        end = segment["end"]
        pid = segment["process"]

        fig.add_trace(go.Bar(
            x=[end - start],
            base=[start],
            y=[pid],
            orientation="h",
            text=[pid],
            textposition="inside",
            hovertemplate=(
                "Process: " + pid +
                "<br>Start: " + str(start) +
                "<br>End: " + str(end) +
                "<extra></extra>"
            )
        ))

    fig.update_layout(
        title="CPU Execution Gantt Chart",
        xaxis_title="Time",
        yaxis_title="Process",
        barmode="overlay",
        showlegend=False,
        height=400
    )

    fig.update_xaxes(dtick=1)
    return fig


# --------------------------------------------------
# Run selected algorithm
# --------------------------------------------------
def run_algorithm(name, processes, quantum):
    if name == "FCFS":
        return fcfs(processes)

    elif name == "SJF":
        return sjf(processes)

    elif name == "Priority":
        return priority_scheduling(processes)

    elif name == "Round Robin":
        return round_robin(processes, quantum)


# --------------------------------------------------
# Streamlit application
# --------------------------------------------------
st.set_page_config(
    page_title="CPU Scheduling Visualizer",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ CPU Scheduling Visualizer")
st.write(
    "Simulate CPU scheduling algorithms and compare their performance."
)

st.sidebar.header("Algorithm Settings")

algorithm = st.sidebar.selectbox(
    "Select Scheduling Algorithm",
    ["FCFS", "SJF", "Priority", "Round Robin"]
)

quantum = st.sidebar.number_input(
    "Time Quantum (Round Robin)",
    min_value=1,
    value=2,
    step=1
)

st.sidebar.info(
    "For Priority Scheduling, a smaller number represents higher priority."
)

st.subheader("Enter Process Information")

default_data = pd.DataFrame({
    "Process": ["P1", "P2", "P3", "P4"],
    "Arrival Time": [0, 1, 2, 3],
    "Burst Time": [5, 3, 8, 2],
    "Priority": [2, 1, 3, 2]
})

edited_data = st.data_editor(
    default_data,
    num_rows="dynamic",
    use_container_width=True
)

run_button = st.button("Run Scheduling", type="primary")


if run_button:

    try:
        # Validate data
        if edited_data.empty:
            st.error("Please enter at least one process.")
            st.stop()

        if edited_data.isnull().any().any():
            st.error("Please fill all process fields.")
            st.stop()

        if edited_data["Process"].duplicated().any():
            st.error("Process names must be unique.")
            st.stop()

        if (edited_data["Arrival Time"] < 0).any():
            st.error("Arrival time cannot be negative.")
            st.stop()

        if (edited_data["Burst Time"] <= 0).any():
            st.error("Burst time must be greater than zero.")
            st.stop()

        if (edited_data["Priority"] < 0).any():
            st.error("Priority cannot be negative.")
            st.stop()

        # Convert data into list of dictionaries
        processes = []

        for _, row in edited_data.iterrows():
            processes.append({
                "id": str(row["Process"]),
                "arrival": int(row["Arrival Time"]),
                "burst": int(row["Burst Time"]),
                "priority": int(row["Priority"])
            })

        # Run selected algorithm
        schedule = run_algorithm(algorithm, processes, quantum)

        metrics = calculate_metrics(processes, schedule)

        st.success(f"{algorithm} scheduling completed!")

        # Gantt Chart
        st.subheader("Gantt Chart")
        st.plotly_chart(draw_gantt(schedule), use_container_width=True)

        # Metrics table
        st.subheader("Process Performance")

        st.dataframe(
            metrics,
            use_container_width=True,
            hide_index=True
        )

        # Average metrics
        avg_waiting = metrics["Waiting Time"].mean()
        avg_turnaround = metrics["Turnaround Time"].mean()
        avg_response = metrics["Response Time"].mean()

        col1, col2, col3 = st.columns(3)

        col1.metric("Average Waiting Time", round(avg_waiting, 2))
        col2.metric("Average Turnaround Time", round(avg_turnaround, 2))
        col3.metric("Average Response Time", round(avg_response, 2))

        # Performance graphs
        st.subheader("Process-wise Performance")

        chart_data = metrics.set_index("Process")[
            ["Waiting Time", "Turnaround Time", "Response Time"]
        ]

        st.bar_chart(chart_data)

        # Algorithm comparison
        st.subheader("Algorithm Comparison")

        comparison = []

        for alg in ["FCFS", "SJF", "Priority", "Round Robin"]:
            alg_schedule = run_algorithm(alg, processes, quantum)
            alg_metrics = calculate_metrics(processes, alg_schedule)

            comparison.append({
                "Algorithm": alg,
                "Average Waiting Time": alg_metrics["Waiting Time"].mean(),
                "Average Turnaround Time": alg_metrics["Turnaround Time"].mean(),
                "Average Response Time": alg_metrics["Response Time"].mean()
            })

        comparison_df = pd.DataFrame(comparison)

        st.dataframe(
            comparison_df.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.bar_chart(
            comparison_df.set_index("Algorithm")[
                ["Average Waiting Time", "Average Turnaround Time"]
            ]
        )

        # Best algorithm by waiting time for this workload
        best = comparison_df.loc[
            comparison_df["Average Waiting Time"].idxmin(),
            "Algorithm"
        ]

        st.info(
            f"Lowest average waiting time for this workload: {best}"
        )

        # Download performance data
        csv = metrics.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Metrics CSV",
            data=csv,
            file_name="cpu_scheduling_metrics.csv",
            mime="text/csv"
        )

    except Exception as e:
        st.error(f"An error occurred: {e}")
