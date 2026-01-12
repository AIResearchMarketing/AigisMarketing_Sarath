"""
SEO/AEO analysis endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException

from dependencies import Services
from models.schemas import (
    SEOAEOAnalysisRequest,
    SEOAEOSummary,
    PromptResult,
    SourceCitation
)

router = APIRouter(prefix="/api/seo-aeo", tags=["SEO/AEO"])


@router.post("/analyze", response_model=SEOAEOSummary)
async def analyze_seo_aeo(request: SEOAEOAnalysisRequest):
    """
    Start SEO/AEO analysis for a brand.
    Analyzes brand mentions in LLM responses, tracks competitors, and identifies sources.
    """
    seo_aeo_service = Services.seo_aeo_service

    if not seo_aeo_service:
        raise HTTPException(status_code=503, detail="SEO/AEO service not available. OpenAI API key required.")

    try:
        # Analyze website if URL provided
        brand_info = None
        if request.brand_url:
            brand_info = await seo_aeo_service.analyze_website(request.brand_url)

        # Generate prompts
        prompts = await seo_aeo_service.generate_prompts(
            brand_name=request.brand_name,
            brand_info=brand_info,
            topics=request.topics,
            num_prompts=request.num_prompts
        )

        # Limit to first 20 for initial response
        sample_prompts = prompts[:min(20, len(prompts))]
        results = await seo_aeo_service.analyze_batch_prompts(
            prompts=sample_prompts,
            brand_name=request.brand_name,
            competitors=request.competitors
        )

        # Calculate statistics
        total_tested = len(results)
        brand_mentions = sum(1 for r in results if r.get("brand_mentioned", False))
        mention_rate = (brand_mentions / total_tested * 100) if total_tested > 0 else 0

        # Collect all sources
        all_sources = []
        source_counts = {}
        for result in results:
            for source in result.get("sources", []):
                domain = source.get("domain", "")
                if domain:
                    source_counts[domain] = source_counts.get(domain, 0) + 1
                    if domain not in [s.get("domain") for s in all_sources]:
                        source_type = await seo_aeo_service.categorize_source(domain)
                        all_sources.append({
                            "domain": domain,
                            "url": source.get("url", ""),
                            "title": source.get("title"),
                            "snippet": source.get("snippet"),
                            "source_type": source_type
                        })

        # Calculate competitor stats
        competitor_stats = []
        if request.competitors:
            for competitor in request.competitors:
                mentions = sum(1 for r in results if competitor in r.get("competitors_mentioned", []))
                rate = (mentions / total_tested * 100) if total_tested > 0 else 0
                competitor_stats.append({
                    "competitor": competitor,
                    "mention_rate": round(rate, 1),
                    "total_prompts": total_tested,
                    "mentions": mentions
                })

        # Find top competitor
        top_competitor = None
        top_competitor_rate = None
        if competitor_stats:
            top_comp = max(competitor_stats, key=lambda x: x["mention_rate"])
            top_competitor = top_comp["competitor"]
            top_competitor_rate = top_comp["mention_rate"]

        return SEOAEOSummary(
            brand_mention_rate=round(mention_rate, 1),
            total_prompts_tested=total_tested,
            total_mentions=brand_mentions,
            top_competitor=top_competitor,
            top_competitor_rate=top_competitor_rate,
            total_sources=len(all_sources)
        )

    except Exception as e:
        print(f"[API] Error in SEO/AEO analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to analyze SEO/AEO: {str(e)}")


@router.post("/full-analysis")
async def full_seo_aeo_analysis(request: SEOAEOAnalysisRequest):
    """
    Run full SEO/AEO analysis with all prompts (may take longer).
    Returns complete analysis with all statistics.
    """
    seo_aeo_service = Services.seo_aeo_service

    print(f"[API] SEO/AEO Analysis request received: brand={request.brand_name}, prompts={request.num_prompts}")
    if not seo_aeo_service:
        raise HTTPException(status_code=503, detail="SEO/AEO service not available. OpenAI API key required.")

    try:
        print(f"[API] Starting SEO/AEO analysis for brand: {request.brand_name}")

        # Analyze website if URL provided
        brand_info = None
        if request.brand_url:
            print(f"[API] Analyzing website: {request.brand_url}")
            brand_info = await seo_aeo_service.analyze_website(request.brand_url)

        # Generate prompts
        print(f"[API] Generating {request.num_prompts} prompts...")
        prompts = await seo_aeo_service.generate_prompts(
            brand_name=request.brand_name,
            brand_info=brand_info,
            topics=request.topics,
            num_prompts=request.num_prompts
        )
        print(f"[API] Generated {len(prompts)} prompts")

        # Analyze all prompts
        print(f"[API] Starting batch analysis of {len(prompts)} prompts...")
        results = await seo_aeo_service.analyze_batch_prompts(
            prompts=prompts,
            brand_name=request.brand_name,
            competitors=request.competitors,
            max_concurrent=5
        )
        print(f"[API] Batch analysis complete: {len(results)} results")

        # Calculate statistics
        total_tested = len(results)
        brand_mentions = sum(1 for r in results if r.get("brand_mentioned", False))
        mention_rate = (brand_mentions / total_tested * 100) if total_tested > 0 else 0

        # Collect sources
        all_sources = []
        source_counts = {}
        for result in results:
            for source in result.get("sources", []):
                domain = source.get("domain", "")
                if domain:
                    source_counts[domain] = source_counts.get(domain, 0) + 1
                    if domain not in [s.get("domain") for s in all_sources]:
                        source_type = await seo_aeo_service.categorize_source(domain)
                        all_sources.append({
                            "domain": domain,
                            "url": source.get("url", ""),
                            "title": source.get("title"),
                            "snippet": source.get("snippet"),
                            "source_type": source_type
                        })

        # Top sources
        top_sources = sorted(
            [{"domain": d, "mention_count": c} for d, c in source_counts.items()],
            key=lambda x: x["mention_count"],
            reverse=True
        )[:10]

        for source in top_sources:
            source["source_type"] = await seo_aeo_service.categorize_source(source["domain"])

        # Competitor stats
        competitor_stats = []
        if request.competitors:
            for competitor in request.competitors:
                mentions = sum(1 for r in results if competitor in r.get("competitors_mentioned", []))
                rate = (mentions / total_tested * 100) if total_tested > 0 else 0
                competitor_stats.append({
                    "competitor": competitor,
                    "mention_rate": round(rate, 1),
                    "total_prompts": total_tested,
                    "mentions": mentions
                })

        top_competitor = None
        top_competitor_rate = None
        if competitor_stats:
            top_comp = max(competitor_stats, key=lambda x: x["mention_rate"])
            top_competitor = top_comp["competitor"]
            top_competitor_rate = top_comp["mention_rate"]

        # Format recent results
        recent_results = []
        for result in results[:10]:
            sources_list = [
                SourceCitation(
                    domain=s.get("domain", ""),
                    url=s.get("url", ""),
                    title=s.get("title"),
                    snippet=s.get("snippet")
                )
                for s in result.get("sources", [])
            ]
            recent_results.append(PromptResult(
                prompt=result.get("prompt", ""),
                topic="General",
                brand_mentioned=result.get("brand_mentioned", False),
                response=result.get("response", "")[:200] + "..." if len(result.get("response", "")) > 200 else result.get("response", ""),
                sources=sources_list,
                competitors_mentioned=result.get("competitors_mentioned", []),
                created_at=datetime.now().isoformat()
            ))

        return {
            "summary": SEOAEOSummary(
                brand_mention_rate=round(mention_rate, 1),
                total_prompts_tested=total_tested,
                total_mentions=brand_mentions,
                top_competitor=top_competitor,
                top_competitor_rate=top_competitor_rate,
                total_sources=len(all_sources)
            ),
            "top_sources": top_sources,
            "competitor_stats": competitor_stats,
            "recent_results": recent_results,
            "all_prompts_count": len(prompts)
        }

    except Exception as e:
        print(f"[API] Error in full SEO/AEO analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to run full analysis: {str(e)}")
