import { Component } from 'react'

class AvatarErrorBoundary extends Component {
    state = {
        hasError: false,
    }

    static getDerivedStateFromError() {
        return {
            hasError: true,
        }
    }

    componentDidCatch(error) {
        console.error(
            '아바타 렌더링 오류:',
            error,
        )

        this.props.onError?.(error)
    }

    render() {
        if (this.state.hasError) {
            return null
        }

        return this.props.children
    }
}

export default AvatarErrorBoundary