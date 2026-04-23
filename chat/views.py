import json
import requests
from django.conf import settings
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods


def _groq_headers():
    api_key = settings.GROQ_API_KEY
    if not api_key:
        raise ValueError('GROQ_API_KEY 환경변수가 설정되지 않았습니다.')
    return {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }


def index(request):
    return render(request, 'chat/index.html', {
        'model': settings.GROQ_MODEL,
        'api_configured': bool(settings.GROQ_API_KEY),
    })


@csrf_exempt
@require_http_methods(['POST'])
def chat_api(request):
    try:
        data = json.loads(request.body)
        messages = data.get('messages', [])
        model = data.get('model', settings.GROQ_MODEL)

        response = requests.post(
            f'{settings.GROQ_BASE_URL}/chat/completions',
            headers=_groq_headers(),
            json={
                'model': model,
                'messages': messages,
                'stream': False,
            },
            timeout=60,
        )
        response.raise_for_status()
        result = response.json()

        return JsonResponse({
            'success': True,
            'message': result['choices'][0]['message']['content'],
            'model': result.get('model', model),
        })

    except ValueError as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=401)
    except requests.exceptions.ConnectionError:
        return JsonResponse({
            'success': False,
            'error': 'Groq API 서버에 연결할 수 없습니다.',
        }, status=503)
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        try:
            detail = e.response.json().get('error', {}).get('message', str(e))
        except Exception:
            detail = str(e)
        return JsonResponse({'success': False, 'error': detail}, status=status)
    except requests.exceptions.Timeout:
        return JsonResponse({
            'success': False,
            'error': '응답 시간이 초과되었습니다. 다시 시도해주세요.',
        }, status=504)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(['POST'])
def chat_stream(request):
    try:
        data = json.loads(request.body)
        messages = data.get('messages', [])
        model = data.get('model', settings.GROQ_MODEL)
        headers = _groq_headers()
    except ValueError as e:
        def _err():
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        return StreamingHttpResponse(_err(), content_type='text/event-stream')

    def generate():
        try:
            with requests.post(
                f'{settings.GROQ_BASE_URL}/chat/completions',
                headers=headers,
                json={
                    'model': model,
                    'messages': messages,
                    'stream': True,
                },
                stream=True,
                timeout=60,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    # SSE lines look like: "data: {...}" or "data: [DONE]"
                    text = line if isinstance(line, str) else line.decode('utf-8')
                    if not text.startswith('data: '):
                        continue
                    payload = text[6:]
                    if payload == '[DONE]':
                        yield f"data: {json.dumps({'content': '', 'done': True})}\n\n"
                        break
                    chunk = json.loads(payload)
                    delta = chunk['choices'][0]['delta']
                    content = delta.get('content') or ''
                    finish = chunk['choices'][0].get('finish_reason')
                    yield f"data: {json.dumps({'content': content, 'done': finish is not None})}\n\n"

        except requests.exceptions.HTTPError as e:
            try:
                detail = e.response.json().get('error', {}).get('message', str(e))
            except Exception:
                detail = str(e)
            yield f"data: {json.dumps({'error': detail})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingHttpResponse(
        generate(),
        content_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        },
    )


@require_http_methods(['GET'])
def get_models(request):
    try:
        response = requests.get(
            f'{settings.GROQ_BASE_URL}/models',
            headers=_groq_headers(),
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        # Groq returns OpenAI-style model list; filter to chat models only
        models = sorted(
            m['id'] for m in data.get('data', [])
            if 'whisper' not in m['id']   # exclude audio models
        )
        return JsonResponse({'success': True, 'models': models})
    except ValueError as e:
        return JsonResponse({'success': False, 'models': [settings.GROQ_MODEL], 'error': str(e)})
    except Exception as e:
        return JsonResponse({'success': False, 'models': [settings.GROQ_MODEL], 'error': str(e)})
