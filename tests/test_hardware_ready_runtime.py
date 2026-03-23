from __future__ import annotations

import unittest

from app.types import (
    CommandType,
    FaultCode,
    Heading,
    MotionPhase,
    MotionProgress,
    MotionRequest,
    PoseEstimate,
    RawSensorFrame,
    RobotPose,
    RobotState,
    SafetyStatus,
)
from core.faults import FaultManager
from core.localization import LocalizationEngine
from core.safety import SafetySupervisor
from config import SimulationConfig
from sim.robot_runtime import SimulationRuntime


class HardwareReadyRuntimeTests(unittest.TestCase):
    def test_motion_requests_progress_over_multiple_ticks(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=5,
                grid_height=3,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=(),
            )
        )

        first = runtime.step()
        second = runtime.step()
        fourth = None
        for _ in range(2):
            fourth = runtime.step()

        self.assertTrue(first.motion_progress.active)
        self.assertEqual(first.motion_progress.encoder_ticks, 0)
        self.assertTrue(second.motion_progress.active)
        self.assertEqual(second.motion_progress.encoder_ticks, 1)
        assert fourth is not None
        self.assertEqual(fourth.pose.cell, (1, 0))

    def test_localization_applies_completed_forward_motion(self) -> None:
        engine = LocalizationEngine(RobotPose(0, 0, Heading.EAST))
        progress = MotionProgress(
            request=MotionRequest(
                request_id=1,
                command_type=CommandType.MOVE_FORWARD,
                label="MOVE_FORWARD",
                expected_ticks=3,
                timeout_ticks=6,
            ),
            phase=MotionPhase.COMPLETED,
            elapsed_ticks=3,
            encoder_ticks=3,
        )

        pose = engine.update(progress, sensor_ok=True)
        self.assertEqual(pose.cell, (1, 0))
        self.assertEqual(pose.heading, Heading.EAST)

    def test_safety_supervisor_only_latches_cliff_while_motion_active(self) -> None:
        supervisor = SafetySupervisor()
        raw = RawSensorFrame(
            timestamp=1,
            left_encoder_count=0,
            right_encoder_count=0,
            left_encoder_delta=0,
            right_encoder_delta=0,
            cliff_left=True,
            cliff_right=True,
            bumper_left=False,
            bumper_right=False,
        )

        idle_status = supervisor.evaluate(raw, MotionProgress.idle_progress())
        active_status = supervisor.evaluate(
            raw,
            MotionProgress(
                request=MotionRequest(
                    request_id=1,
                    command_type=CommandType.MOVE_FORWARD,
                    label="MOVE_FORWARD",
                    expected_ticks=3,
                    timeout_ticks=6,
                ),
                phase=MotionPhase.IN_PROGRESS,
                elapsed_ticks=1,
                encoder_ticks=1,
            ),
        )

        self.assertEqual(idle_status, SafetyStatus.CLEAR)
        self.assertEqual(active_status, SafetyStatus.CLIFF_LATCHED)

    def test_fault_manager_surfaces_stall_and_stale_sensor_faults(self) -> None:
        manager = FaultManager()
        raw = RawSensorFrame(
            timestamp=4,
            left_encoder_count=0,
            right_encoder_count=0,
            left_encoder_delta=0,
            right_encoder_delta=0,
            cliff_left=False,
            cliff_right=False,
            bumper_left=False,
            bumper_right=False,
            sensor_ok=True,
            sensor_stale=False,
        )
        stalled_progress = MotionProgress(
            request=MotionRequest(
                request_id=9,
                command_type=CommandType.MOVE_FORWARD,
                label="MOVE_FORWARD",
                expected_ticks=3,
                timeout_ticks=6,
            ),
            phase=MotionPhase.IN_PROGRESS,
            elapsed_ticks=3,
            encoder_ticks=0,
            stalled_ticks=2,
        )

        fault = manager.evaluate(
            raw,
            stalled_progress,
            SafetyStatus.CLEAR,
            PoseEstimate(0, 0, Heading.EAST, confidence=1.0),
        )
        self.assertIsNotNone(fault)
        assert fault is not None
        self.assertEqual(fault.code, FaultCode.STALL_DETECTED)

        stale_raw = RawSensorFrame(
            timestamp=5,
            left_encoder_count=0,
            right_encoder_count=0,
            left_encoder_delta=0,
            right_encoder_delta=0,
            cliff_left=False,
            cliff_right=False,
            bumper_left=False,
            bumper_right=False,
            sensor_ok=False,
            sensor_stale=True,
        )
        stale_fault = manager.evaluate(
            stale_raw,
            MotionProgress.idle_progress(),
            SafetyStatus.SENSOR_STALE,
            PoseEstimate(0, 0, Heading.EAST, confidence=1.0),
        )
        self.assertIsNotNone(stale_fault)
        assert stale_fault is not None
        self.assertEqual(stale_fault.code, FaultCode.SENSOR_STALE)

        timed_out_progress = MotionProgress(
            request=MotionRequest(
                request_id=10,
                command_type=CommandType.MOVE_FORWARD,
                label="MOVE_FORWARD",
                expected_ticks=3,
                timeout_ticks=6,
            ),
            phase=MotionPhase.STOPPED,
            elapsed_ticks=6,
            encoder_ticks=1,
            stalled_ticks=3,
            timed_out=True,
        )
        timeout_fault = manager.evaluate(
            raw,
            timed_out_progress,
            SafetyStatus.CLEAR,
            PoseEstimate(0, 0, Heading.EAST, confidence=1.0),
        )
        self.assertIsNotNone(timeout_fault)
        assert timeout_fault is not None
        self.assertEqual(timeout_fault.code, FaultCode.MOTION_TIMEOUT)

    def test_motion_timeout_transitions_runtime_into_fault(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=5,
                grid_height=3,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=(),
            )
        )
        runtime.world.force_stall = True

        status = None
        for _ in range(12):
            status = runtime.step()
            if status.state is RobotState.FAULT:
                break

        self.assertIsNotNone(status)
        assert status is not None
        self.assertEqual(status.state, RobotState.FAULT)
        self.assertIsNotNone(status.active_fault)
        assert status.active_fault is not None
        self.assertEqual(status.active_fault.code, FaultCode.STALL_DETECTED)


if __name__ == "__main__":
    unittest.main()
