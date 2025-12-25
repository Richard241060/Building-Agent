"""BA Core - Logging"""
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import logging.handlers
import sys
import time
import json
from contextlib import contextmanager
from dataclasses import dataclass, field

class StructuredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)
        return json.dumps(log_data, ensure_ascii=False)

class SimpleFormatter(logging.Formatter):
    DEFAULT_FORMAT = '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    def __init__(self):
        super().__init__(self.DEFAULT_FORMAT, self.DATE_FORMAT)
    
    def format(self, record: logging.LogRecord) -> str:
        if hasattr(record, 'extra_data') and record.extra_data:
            extras = ', '.join(f"{k}={v}" for k, v in record.extra_data.items())
            record.msg = f"{record.msg} ({extras})"
        return super().format(record)

class BALogger(logging.LoggerAdapter):
    def __init__(self, logger: logging.Logger, extra: Optional[Dict] = None):
        super().__init__(logger, extra or {})
    
    def process(self, msg: str, kwargs: Dict) -> tuple:
        extra_data = {}
        if self.extra:
            extra_data.update(self.extra)
        if 'extra' in kwargs:
            extra_data.update(kwargs['extra'])
        if extra_data:
            if 'extra' not in kwargs:
                kwargs['extra'] = {}
            kwargs['extra']['extra_data'] = extra_data
        return msg, kwargs
    
    @contextmanager
    def timer(self, operation: str, extra: Optional[Dict] = None):
        start = time.time()
        self.debug(f"Starting: {operation}", extra=extra)
        try:
            yield
        finally:
            duration = time.time() - start
            log_extra = (extra or {}).copy()
            log_extra['duration'] = round(duration, 3)
            log_extra['operation'] = operation
            self.info(f"Operation completed: {operation}", extra=log_extra)
    
    def with_context(self, **context) -> 'BALogger':
        merged_extra = self.extra.copy()
        merged_extra.update(context)
        return BALogger(self.logger, merged_extra)

@dataclass
class LoggingConfig:
    level: str = 'INFO'
    format: str = 'simple'
    log_file: Optional[str] = None
    rotation_size: int = 10 * 1024 * 1024
    backup_count: int = 5
    console: bool = True

def setup_logging(level: str = 'INFO', format: str = 'simple', log_file: Optional[str] = None,
                  rotation_size: int = 10 * 1024 * 1024, backup_count: int = 5, console: bool = True):
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    root_logger.handlers.clear()
    
    formatter = StructuredFormatter() if format == 'json' else SimpleFormatter()
    
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    if log_file:
        from pathlib import Path
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=rotation_size, backupCount=backup_count, encoding='utf-8')
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    logging.info(f"Logging configured: level={level}, format={format}, file={log_file or 'none'}")

def get_logger(name: str, **context) -> BALogger:
    base_logger = logging.getLogger(name)
    return BALogger(base_logger, context)

@dataclass
class PerformanceMetric:
    name: str
    duration: float
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

class PerformanceTracker:
    def __init__(self):
        self._metrics: Dict[str, list] = {}
        self._logger = get_logger(__name__)
    
    @contextmanager
    def measure(self, name: str, metadata: Optional[Dict] = None):
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            metric = PerformanceMetric(name=name, duration=duration, metadata=metadata or {})
            if name not in self._metrics:
                self._metrics[name] = []
            self._metrics[name].append(metric)
            self._logger.debug(f"Performance: {name}", extra={'duration': round(duration, 3), 'metric_name': name})
    
    def get_metrics(self, name: Optional[str] = None):
        if name:
            return self._metrics.get(name, [])
        all_metrics = []
        for metrics in self._metrics.values():
            all_metrics.extend(metrics)
        return all_metrics
    
    def get_average(self, name: str) -> float:
        metrics = self._metrics.get(name, [])
        if not metrics:
            return 0.0
        total = sum(m.duration for m in metrics)
        return total / len(metrics)
    
    def get_stats(self, name: str) -> Dict[str, float]:
        metrics = self._metrics.get(name, [])
        if not metrics:
            return {'count': 0, 'average': 0.0, 'min': 0.0, 'max': 0.0}
        durations = [m.duration for m in metrics]
        return {
            'count': len(durations),
            'average': sum(durations) / len(durations),
            'min': min(durations),
            'max': max(durations),
        }
    
    def clear(self):
        self._metrics.clear()

_global_tracker = PerformanceTracker()

def get_performance_tracker() -> PerformanceTracker:
    return _global_tracker

__all__ = ['StructuredFormatter', 'SimpleFormatter', 'BALogger', 'LoggingConfig',
           'setup_logging', 'get_logger', 'PerformanceMetric', 'PerformanceTracker',
           'get_performance_tracker']
