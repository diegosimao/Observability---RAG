from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics.view import View, ExplicitBucketHistogramAggregation

def setup_telemetry(service_name: str):
    resource = Resource.create({"service.name": service_name})
    
    # Views for Histograms
    score_view = View(
        instrument_name="rag_retrieval_score",
        meter_name="rag-service", 
        aggregation=ExplicitBucketHistogramAggregation(
            boundaries=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
        )
    )
    score_view_faithfulness = View(
        instrument_name="rag_faithfulness_score",
        meter_name="rag-service", 
        aggregation=ExplicitBucketHistogramAggregation(
            boundaries=[0.0, 0.5, 1.0]
        )
    )
    score_view_relevance = View(
        instrument_name="rag_relevance_score",
        meter_name="rag-service", 
        aggregation=ExplicitBucketHistogramAggregation(
            boundaries=[0.0, 0.5, 1.0]
        )
    )

    # Tracing Setup
    trace_provider = TracerProvider(resource=resource)
    otlp_trace_exporter = OTLPSpanExporter(endpoint="http://otel-collector:4317", insecure=True)
    trace_provider.add_span_processor(BatchSpanProcessor(otlp_trace_exporter))
    trace.set_tracer_provider(trace_provider)

    # Metrics Setup
    otlp_metric_exporter = OTLPMetricExporter(endpoint="http://otel-collector:4317", insecure=True)
    metric_reader = PeriodicExportingMetricReader(otlp_metric_exporter)
    meter_provider = MeterProvider(
        resource=resource, 
        metric_readers=[metric_reader],
        views=[score_view, score_view_faithfulness, score_view_relevance]
    )
    metrics.set_meter_provider(meter_provider)
    
    return trace.get_tracer(service_name), metrics.get_meter(service_name)

tracer, meter = setup_telemetry("rag-service")
